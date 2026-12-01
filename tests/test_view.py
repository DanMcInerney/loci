"""`view` (LEDGER-AND-MENTAL-MAP §3.1) through `Memory` and through an MCP client: a look's files come back exactly as stored, a
legend says what the look and its annotations say, and the files outlive a `forget`. The places are made with `Memory.remember`
in the stage 1 schema, over real files in a tmp folder whose bytes are not decodable images on purpose: loci never reads pixels."""
from __future__ import annotations

import base64
from pathlib import Path

import anyio
import pytest

import loci
from loci import server
from loci.errors import LociError

JPEG = b"\xff\xd8\xff\xe0not a picture " + bytes(range(256)) * 4
JPEG_2 = b"\xff\xd8\xff\xe0another one " + bytes(range(255, -1, -1)) * 4
PNG = b"\x89PNG\r\n\x1a\nnot a picture either " + bytes(range(200))
DEPTH = b"\x93NUMPY depth map" + bytes(range(100))
OVER = b"\xff\xd8\xff" + bytes(range(256)) * 20_500                      # more than 5 MiB
SETUP = {"body": {"r": 0.18, "h": 0.1}, "sensors": {"front": {"hfov_deg": 90, "vfov_deg": 67, "range_m": 6}}}
SOFA = {"id": "new", "kind": "sofa", "at": {"ahead_m": 3.0, "left_m": 0.0, "sigma_m": 0.2}}
SOCK = {"id": "new", "kind": "sock", "at": {"ahead_m": 1.0, "left_m": 0.0, "sigma_m": 0.1}}


@pytest.fixture
def frames(tmp_path: Path) -> Path:
    folder = tmp_path / "frames"
    folder.mkdir()
    for name, content in (("k0.jpg", JPEG), ("k12.jpg", JPEG_2), ("k12.png", PNG), ("k12.npy", DEPTH), ("big.jpg", OVER)):
        (folder / name).write_bytes(content)
    return folder


@pytest.fixture
def place(tmp_path: Path, frames: Path):
    with loci.open(tmp_path / "home", files=frames) as opened:
        yield opened


def first_look(place) -> dict:
    """The first look: the robot at the origin facing +x with a sofa three metres ahead; returns the reply's data."""
    return place.remember({"files": ["k0.jpg"], "setup": SETUP, "seen": [SOFA], "detail": True}).data


def second_look(place, files, seen=(SOCK,), **more) -> dict:
    """A later look half a metre ahead, facing the same way, that writes only what it chooses to."""
    return place.remember({"files": files, "pose": {"x": 0.5, "y": 0.0, "yaw_deg": 0, "sigma_m": 0.1, "yaw_sigma_deg": 2},
                           "seen": list(seen), **more}).data


def test_the_files_come_back_exactly_as_stored_whether_the_look_is_named_by_its_id_or_by_a_file_name_a_reply_printed(place, frames):
    made = first_look(place)
    by_id, by_name = place.view({"look": made["look"]}), place.view({"look": "k0.jpg"})
    assert by_id.images == by_name.images == (("image/jpeg", JPEG),)
    assert (frames / "k0.jpg").read_bytes() == JPEG == by_id.images[0][1], "the stored copy is the file, byte for byte"
    assert by_id.text == by_name.text and by_id.text.startswith(made["look"])


def test_a_damaged_image_is_withheld_and_said_to_be_damaged_and_the_others_still_come_back(place):
    """A damaged file is not the file, and a host can refuse a broken image and with it the whole request (STORE §12, 8 November 2026)."""
    first_look(place)
    made = second_look(place, ["k12.jpg", "k12.png"])
    kept = place.view({"look": made["look"], "detail": True}).data["files"]
    Path(kept[0]["path"]).write_bytes(b"what a torn write left")
    reply = place.view({"look": made["look"], "detail": True})
    assert reply.images == (("image/png", PNG),)
    assert [(file["name"], file["shown"], file.get("damaged")) for file in reply.data["files"]] == [("k12.jpg", False, True), ("k12.png", True, None)]
    assert "damaged or missing: not the bytes loci stored) stored at " in reply.text.splitlines()[1]


def test_a_file_gone_from_the_place_is_said_and_does_not_break_the_legend(place):
    made = first_look(place)
    Path(place.view({"look": made["look"], "detail": True}).data["files"][0]["path"]).unlink()
    reply = place.view({"look": made["look"]})
    assert reply.images == () and "damaged or missing" in reply.text and "sofa" in reply.text, "what the look said is still there"


def test_a_damaged_image_comes_back_once_the_same_bytes_arrive_again(place):
    made = first_look(place)
    Path(place.view({"look": made["look"], "detail": True}).data["files"][0]["path"]).write_bytes(b"what a torn write left")
    place.remember({"files": ["k0.jpg"], "pose": "same"})
    assert place.view({"look": made["look"]}).images == (("image/jpeg", JPEG),)


def test_a_look_holding_several_files_shows_the_first_two_images_and_lists_the_rest_with_why(place):
    first_look(place)
    made = second_look(place, ["k12.jpg", "k12.png", "k0.jpg", "k12.npy", "big.jpg"])
    reply = place.view({"look": made["look"], "detail": True})
    assert reply.images == (("image/jpeg", JPEG_2), ("image/png", PNG))                  # the look's first two images, in its order
    assert [(file["name"], file["shown"]) for file in reply.data["files"]] == [
        ("k12.jpg", True), ("k12.png", True), ("k0.jpg", False), ("k12.npy", False), ("big.jpg", False)]
    files = reply.text.splitlines()[1]
    assert "k0.jpg (front, image/jpeg, " in files and "only 2 images a call)" in files
    assert "not an image a host can show)" in files and "over 5 MiB)" in files


def test_the_files_argument_picks_which_files_in_the_order_asked_and_names_the_ones_it_cannot_find(place):
    first_look(place)
    made = second_look(place, ["k12.jpg", "k12.png", "k0.jpg"])
    reply = place.view({"look": made["look"], "files": ["k12.png", "k12.jpg"], "detail": True})
    assert reply.images == (("image/png", PNG), ("image/jpeg", JPEG_2))
    assert [(file["name"], file["shown"]) for file in reply.data["files"]] == [("k12.jpg", True), ("k12.png", True), ("k0.jpg", False)]
    assert "only 2 images" not in reply.text and "k0.jpg (front, image/jpeg, " in reply.text and "not asked for)" in reply.text
    with pytest.raises(LociError) as refused:
        place.view({"look": made["look"], "files": ["k12.npy"]})
    assert (refused.value.code, refused.value.where) == ("invalid_field", "files[0]") and "k12.jpg" in refused.value.allowed


def test_an_image_over_the_size_cap_and_a_file_that_is_no_image_are_listed_never_shown(place):
    first_look(place)
    made = second_look(place, ["big.jpg", "k12.npy"])
    reply = place.view({"look": made["look"], "detail": True})
    assert reply.images == () and [file["shown"] for file in reply.data["files"]] == [False, False]
    assert [(file["name"], file["media_type"], file["bytes"]) for file in reply.data["files"]] == [
        ("big.jpg", "image/jpeg", len(OVER)), ("k12.npy", "application/x-npy", len(DEPTH))]
    assert "over 5 MiB" in reply.text and "not an image" in reply.text


def test_the_legend_says_the_looks_time_files_sensors_and_pose_with_its_doubt_and_what_its_annotations_say(place):
    first_look(place)
    made = place.remember({"files": ["k12.jpg"], "time": "2026-12-14T09:40:05Z",
                           "pose": {"x": 1.2, "y": 0.4, "yaw_deg": 90, "sigma_m": 0.1, "yaw_sigma_deg": 5},
                           "seen": [{"id": "new", "kind": "sock", "attributes": {"colour": "blue"},
                                     "at": {"ahead_m": 0.8, "left_m": -0.2, "sigma_m": 0.1}}], "detail": True}).data
    sock = made["handles"][0]
    reply = place.view({"look": made["look"], "detail": True})
    lines = reply.text.splitlines()
    assert lines[0] == f"{made['look']} at 2026-12-14T09:40:05Z."
    assert lines[1].startswith("Files: k12.jpg (front, image/jpeg, ") and lines[1].endswith(", shown).")
    assert lines[2] == "Pose: map (1.20, 0.40, 0.00) +-0.10 m, yaw 90 +-5 deg."
    assert lines[3].startswith("Sensors: front yaw 90 pitch 0, 90 x 67 deg, range 6 m")
    annotated = next(line for line in lines if line.startswith("Annotations (as stated): "))
    assert f"{sock}: kind sock" in annotated and "colour blue" in annotated
    assert reply.data["look"] == made["look"] and reply.data["time"] == "2026-12-14T09:40:05Z"
    assert reply.data["pose"]["yaw_deg"] == 90 and reply.data["pose"]["yaw_sigma_deg"] == 5 and reply.data["pose"]["sigma_m"] == 0.1
    assert [view["sensor"] for view in reply.data["views"]] == ["front"]
    assert {claim["subject"] for claim in reply.data["annotations"]} >= {sock} and all(claim["state"] == "in force" for claim in reply.data["annotations"])
    assert set(reply.data) == {"look", "time", "files", "pose", "views", "annotations", "in_cone"}


def test_believed_things_in_the_cones_that_the_look_did_not_annotate_are_listed_as_occlusion_unknown(place):
    sofa = first_look(place)["handles"][0]
    made = second_look(place, ["k12.jpg"])
    sock = made["handles"][0]
    later = place.view({"look": made["look"], "detail": True})
    assert f"In its cones, not annotated (occlusion unknown): {sofa} 2.5 m." in later.text
    assert [(item["id"], item["distance_m"]) for item in later.data["in_cone"]] == [(sofa, 2.5)]
    earlier = place.view({"look": "k0.jpg"})
    assert sock not in earlier.text and "In its cones" not in earlier.text      # the sock was first stated at the second look: not yet believed at the first


def test_the_legend_of_an_old_look_judges_its_cones_as_of_that_look_not_as_of_now(place):
    """At 09:00 the cone held a cat (1.55 m) and a mug (2.02 m) that the look did not annotate. Since then the mug moved behind the robot, the cat was
    looked for three times and not found (believed gone), and a lamp first stated at 10:05 stands in that cone: none of that is in the 09:00 legend."""
    seen = lambda kind, ahead, left: {"id": "new", "kind": kind, "at": {"ahead_m": ahead, "left_m": left, "sigma_m": 0.1}}
    early = place.remember({"time": "2026-12-14T08:50:00Z", "files": ["k0.jpg"], "setup": SETUP, "seen": [seen("mug", 2, 0.3), seen("cat", 1.5, -0.4)]}).data
    mug, cat = early["handles"]
    old = place.remember({"time": "2026-12-14T09:00:00Z", "files": ["k12.jpg"], "pose": "same", "seen": [SOFA]}).data
    place.remember({"time": "2026-12-14T09:10:00Z", "pose": "same", "seen": [{"id": mug, "at": {"ahead_m": -3, "left_m": 0, "sigma_m": 0.1}}]})
    for minute in (20, 30, 40):
        place.remember({"time": f"2026-12-14T09:{minute}:00Z", "pose": "same", "not_seen": [{"id": cat}]})
    lamp = place.remember({"time": "2026-12-14T10:05:00Z", "pose": "same", "seen": [seen("lamp", 2.5, 0.5)]}).data["handles"][0]
    reply = place.view({"look": old["look"], "detail": True})
    assert [(item["id"], item["distance_m"]) for item in reply.data["in_cone"]] == [(cat, 1.552), (mug, 2.022)]
    assert lamp not in reply.text and f"{cat} 1.6 m, {mug} 2.0 m" in reply.text


def test_a_file_a_host_cannot_show_is_listed_with_the_path_the_place_keeps_it_at(place):
    made = place.remember({"files": ["k12.npy"], "note": "depth"}).data
    reply = place.view({"look": made["look"], "detail": True})
    (entry,) = reply.data["files"]
    assert entry["shown"] is False and Path(entry["path"]).read_bytes() == DEPTH
    assert f"not an image a host can show) stored at {entry['path']}" in reply.text


def test_a_reannotation_marks_the_replaced_estimate_and_both_stay_in_the_record(place):
    made = first_look(place)
    sofa = made["handles"][0]
    place.remember({"look": made["look"], "seen": [{"id": sofa, "at": {"ahead_m": 3.4, "left_m": 0.0, "sigma_m": 0.2}}]})
    reply = place.view({"look": made["look"], "detail": True})
    assert "re-annotated; was position" in reply.text
    states = [(claim["attribute"], claim["state"]) for claim in reply.data["annotations"] if claim["subject"] == sofa]
    assert ("loci.position", "superseded") in states and ("loci.position", "in force") in states


def test_forgetting_a_looks_annotations_never_takes_its_files_and_the_legend_then_lists_none(place):
    made = first_look(place)
    place.forget({"observation": made["observation"], "reason": "wrong room"})
    reply = place.view({"look": made["look"]})
    assert reply.images == (("image/jpeg", JPEG),) and "Annotations: none." in reply.text


def test_a_look_with_no_files_returns_its_legend_and_no_images_and_a_look_with_no_pose_says_so(place):
    first_look(place)
    bare = place.remember({"seen": [SOCK], "detail": True}).data                  # no pose: its positions stay in its own view frame
    reply = place.view({"look": bare["look"]})
    assert reply.images == () and "Files: none." in reply.text and "No pose" in reply.text and bare["look"] in reply.text


def test_a_pose_without_a_yaw_is_shown_and_the_legend_says_its_positions_are_in_the_looks_view_frame(place):
    first_look(place)
    made = place.remember({"files": ["k12.jpg"], "pose": {"x": 3, "y": 1}, "seen": [SOCK], "detail": True}).data
    pose = next(line for line in place.view({"look": made["look"]}).text.splitlines() if line.startswith("Pose: "))
    assert pose.startswith("Pose: map (3.00, 1.00, 0.00)") and f"no yaw, so its positions are in view frame view-{made['look']}" in pose


def test_an_unknown_look_is_refused_with_the_latest_looks_as_a_reply_prints_them(place):
    with pytest.raises(LociError) as none_yet:
        place.view({"look": "r-nothing"})
    assert (none_yet.value.code, none_yet.value.where) == ("unknown_look", "look") and none_yet.value.allowed
    ids = [first_look(place)["look"]]
    for _ in range(6):
        ids.append(second_look(place, ["k12.jpg"])["look"])
    with pytest.raises(LociError) as refused:
        place.view({"look": "r-nothing"})
    assert refused.value.code == "unknown_look" and refused.value.where == "look"
    assert [entry.split(" ")[0] for entry in refused.value.allowed] == ids[-5:] and refused.value.allowed[-1].endswith("(k12.jpg)")
    with pytest.raises(LociError) as bad:
        place.view({})
    assert (bad.value.code, bad.value.where) == ("one_target", "view")


def test_recall_id_that_names_a_look_and_no_thing_answers_the_looks_legend_and_no_images(place):
    """A reply names a look by its r- id or its file, and what a reply prints is accepted back as an id: the pose, annotations and cone
    things of a look without paying for its image."""
    sofa = first_look(place)["handles"][0]
    made = second_look(place, ["k12.jpg"])
    legend = place.view({"look": made["look"], "detail": True})
    assert legend.images
    for ref in (made["look"], "k12.jpg"):
        got = place.recall({"id": ref, "detail": True})
        assert got.images == () and got.data["form"] == "id"
        lines, shown = got.text.splitlines(), legend.text.splitlines()
        assert lines[0] == shown[0] and lines[2:] == shown[2:], "the legend, as view gives it"
        assert lines[1].startswith("Files: k12.jpg (front, image/jpeg, ") and ", not asked for) stored at " in lines[1]
        assert {key: value for key, value in got.data.items() if key not in ("form", "now")}.keys() == legend.data.keys()
        assert got.data["pose"] == legend.data["pose"] and got.data["annotations"] == legend.data["annotations"] and got.data["in_cone"][0]["id"] == sofa
    assert "Pose: map (0.50, 0.00, 0.00)" in got.text and "In its cones, not annotated (occlusion unknown): " + sofa in got.text


def test_recall_id_names_a_file_without_its_extension_and_says_so_once(place):
    first_look(place)
    got = place.recall({"id": "k0"})
    assert got.text.startswith("Normalized: id 'k0' read as the look of 'k0.jpg'.\nr-") and "\nFiles: k0.jpg" in got.text
    assert "Normalized" not in place.recall({"id": "k0"}).text, "a kind of rewrite is said once a session"


def test_recall_id_that_could_be_a_thing_and_a_look_is_the_thing(place):
    made = first_look(place)
    place.remember({"look": made["look"], "seen": [{"id": "new", "kind": "bag", "name": "k0.jpg"}]})
    got = place.recall({"id": "k0.jpg"})
    assert got.data["form"] == "id" and got.data["items"][0]["kind"] == "bag" and "Files:" not in got.text


def test_recall_id_that_names_neither_a_thing_nor_a_look_stays_unknown_thing_and_a_filter_is_still_refused(place):
    made = first_look(place)
    with pytest.raises(LociError) as refused:
        place.recall({"id": "k99.jpg"})
    assert (refused.value.code, refused.value.where) == ("unknown_thing", "recall.id")
    with pytest.raises(LociError) as filtered:
        place.recall({"id": made["look"], "near": {"x": 0, "y": 0}})
    assert (filtered.value.code, filtered.value.where) == ("invalid_recall", "recall.near")
    with pytest.raises(LociError) as past:                                   # a legend is what is known now: never the answer to a past question
        place.recall({"id": made["look"], "known_at": "2099-01-01T00:00:00Z"})
    assert (past.value.code, past.value.where) == ("invalid_recall", "recall.known_at") and past.value.allowed[0] == "known_at applies to a thing's id"
    thing = made["handles"][0]
    assert place.recall({"id": thing, "known_at": "2099-01-01T00:00:00Z"}).data["items"][0]["id"] == thing, "known_at goes with a thing's id"
    with pytest.raises(LociError) as early:                                  # a look that had not happened as of the question is no look yet
        place.recall({"id": made["look"], "as_of": "2000-01-01T00:00:00Z"})
    assert early.value.code == "unknown_thing"


def test_a_view_dropping_a_request_id_says_so_like_every_tool(place):
    made = first_look(place)
    reply = place.view({"look": made["look"], "request_id": "x"})
    assert reply.text.splitlines()[0] == "Normalized: request_id dropped." and reply.images


# --- over MCP --------------------------------------------------------------------------------------------------------------------------

def test_over_mcp_a_view_is_the_legend_then_the_images_as_stored_and_no_structured_content(place):
    """The strongest boundary for the image blocks: a real tool call through an SDK client against the real server object."""
    from mcp import Client

    first_look(place)
    made = second_look(place, ["k12.jpg", "k12.png", "k12.npy"])

    async def play():
        async with Client(server.build_server(place)) as client:
            return await client.call_tool("view", {"look": "k12.png"}), await client.call_tool("view", {"look": made["look"], "detail": True})

    plain, detailed = anyio.run(play)
    for result in (plain, detailed):
        kinds = [block.type for block in result.content]
        assert kinds[0] == "text" and kinds[-2:] == ["image", "image"] and result.structured_content is None and not result.is_error
        images = [block for block in result.content if block.type == "image"]
        assert [(block.mime_type, base64.b64decode(block.data)) for block in images] == [("image/jpeg", JPEG_2), ("image/png", PNG)]
    assert [block.type for block in detailed.content] == ["text", "text", "image", "image"]


def test_over_mcp_an_unknown_look_is_an_error_result_with_the_latest_looks(place):
    from mcp import Client
    made = first_look(place)

    async def play():
        async with Client(server.build_server(place)) as client:
            return await client.call_tool("view", {"look": "nope"})

    result = anyio.run(play)
    assert result.is_error and made["look"] in result.content[0].text and "unknown_look" in result.content[0].text


@pytest.mark.parametrize("call, where", [({}, "view"), ({"map": False}, "view"), ({"look": "k0", "map": True}, "view"),
                                         ({"files": ["k0.jpg"]}, "view")])
def test_a_view_without_exactly_one_form_is_one_target(place, call, where):
    first_look(place)
    with pytest.raises(LociError) as refused:
        place.view(call)
    assert (refused.value.code, refused.value.where) == ("one_target", where)
    assert refused.value.allowed == ["look (an old look)", "map=true (your map)"]


@pytest.mark.parametrize("call, where, allowed", [
    ({"map": True, "files": ["k0.jpg"]}, "files", ["map=true with near, radius_m, as_of"]),
    ({"look": "k0", "near": "self"}, "near", ["look with files"]),
    ({"look": "k0", "as_of": "2026-12-14T09:00:00Z"}, "as_of", ["look with files"]),
    ({"look": "k0", "radius_m": 3}, "radius_m", ["look with files"])])
def test_a_view_key_that_does_not_go_with_its_form_is_invalid_field_at_that_key(place, call, where, allowed):
    first_look(place)
    with pytest.raises(LociError) as refused:
        place.view(call)
    assert (refused.value.code, refused.value.where, refused.value.allowed) == ("invalid_field", where, allowed)


def test_the_map_form_reads_as_of_as_recall_does_and_draws_what_was_known_then(place):
    first_look(place)
    with pytest.raises(LociError) as bad:
        place.view({"map": True, "as_of": "yesterday-ish"})
    assert (bad.value.code, bad.value.where) == ("invalid_time", "as_of")
    with pytest.raises(LociError) as early:                  # before the first look the robot has no pose to stand at
        place.view({"map": True, "near": "self", "radius_m": 4, "as_of": 1_765_000_000})
    assert (early.value.code, early.value.where) == ("unplaced", "near")
    assert place.view({"map": True, "as_of": 1_765_000_000}).images == (), "and the map as of then holds nothing"
    assert place.view({"look": "k0.jpg", "map": False}).images, "a false map holds no form: the look form is as it was"
