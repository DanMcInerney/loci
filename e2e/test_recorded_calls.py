"""What the agent's server (`loci serve --recorded`) answers to the calls the logs of real runs show it making, through real processes
(`recorded-calls`' group, a few seconds): withdrawing what it said at a look by naming the look, asking for a look by `recall id`,
`near` the robot itself, a `what` of alternatives, and no `detail` on offer (though a program that sends it is answered). The loop's
server (`--producer loop`) and the agent's share one place. The scenario is played once per worker (`@cache`)."""
from __future__ import annotations

import atexit
import json
import shutil
import tempfile
from functools import cache
from pathlib import Path

import pytest
from loci_stdio import connect, run, serve_argv

pytestmark = pytest.mark.xdist_group("recorded-calls")

SETUP = {"sensors": {"camera": {"hfov_deg": 90, "range_m": 8}}}
ROOTS: list[Path] = []
atexit.register(lambda: [shutil.rmtree(root, ignore_errors=True) for root in ROOTS])


def at(ahead: float, left: float = 0.0) -> dict:
    return {"ahead_m": ahead, "left_m": left, "sigma_m": 0.1}


async def scenario(root: Path) -> dict:
    """The loop records two looks (the robot at the origin, then 4 m ahead); the agent annotates both, withdraws the second by its file
    name, asks for the first by `recall id`, asks near itself and for a list of alternatives, and lists its tools."""
    out: dict = {}
    place, files = root / "place", root / "files"
    files.mkdir(parents=True)
    async with connect(serve_argv(place, files, producer="loop")) as loop, connect(serve_argv(place, recorded=True)) as agent:
        out["tools"], out["instructions"] = agent.tools, agent.instructions
        looks = []
        for name, pose in (("k0.png", None), ("k1.png", {"x": 4.0, "y": 0.0, "yaw_deg": 0, "sigma_m": 0.05})):
            (files / name).write_bytes(b"\x89PNG\r\n\x1a\n frame " + name.encode())
            call = {"files": [name], "time": f"2026-12-14T09:0{len(looks)}:00Z", "detail": True, **({"setup": SETUP} if pose is None else {"pose": pose})}
            reply = await loop.call("remember", call)
            assert reply.error is None, reply.error
            looks.append(reply.data["observation"])
        out["looks"] = looks
        first = await agent.call("remember", {"look": "k0.png", "seen": [{"id": "new", "kind": "mug", "name": "red mug", "at": at(2.0)},
                                                                         {"id": "new", "kind": "pickup truck", "attributes": {"colour": "blue"}, "at": at(3.0)}],
                                 "detail": True})
        assert first.error is None, first.error
        out["mug"], out["truck"] = first.data["handles"]
        wrong = await agent.call("remember", {"look": "k1.png", "seen": [{"id": "new", "kind": "cone", "at": at(-2.0)}], "detail": True})
        out["cone"] = wrong.data["handles"][0]
        out["before"] = await agent.call("recall", {"what": "cone"})
        out["forgot"] = await agent.call("forget", {"observation": "k1.png", "reason": "the sign was wrong", "detail": True})
        out["after"] = await agent.call("recall", {"what": "cone"})
        out["again"] = await agent.call("forget", {"observation": "k1.png", "reason": "again"})
        out["by_id"] = await agent.call("recall", {"id": "k0.png"})
        out["by_r_id"] = await agent.call("recall", {"id": looks[0]})
        out["near_self"] = await agent.call("recall", {"near": {"id": "self"}, "radius_m": 3.5})
        out["self_what"] = await agent.call("recall", {"what": "blue pickup truck", "self": True, "radius_m": 40})
        out["alternatives"] = await agent.call("recall", {"what": "tote crate mug shelving box"})
        out["brief_beside"] = await agent.call("recall", {"id": out["mug"], "brief": True})
        out["path"] = await agent.call("recall", {"self": True, "limit": 15})
        out["with_detail"] = await agent.call("recall", {"id": out["mug"], "detail": True})
        named = await agent.call("remember", {"look": out["looks"][1], "seen": [{"id": "grey sofa right ahead", "kind": "sofa", "at": {"ahead_m": 2.0}}], "detail": True})
        out["sofa"] = named.data["handles"][0]
        out["by_name"] = await agent.call("recall", {"what": "grey sofa ahead"})
        out["couch"] = await agent.call("recall", {"what": "couch", "detail": True})
        out["brief"] = await agent.call("recall", {"brief": True})
        out["before_compaction"] = await agent.call("hook", {"event": "PreCompact"})
        out["after_compaction"] = await agent.call("hook", {"event": "SessionStart"})
    return out


@cache
def played() -> dict:
    root = Path(tempfile.mkdtemp(prefix="loci-recorded-calls-"))
    ROOTS.append(root)
    return run(scenario(root))


def test_the_agents_server_offers_no_detail_on_any_tool_but_a_program_that_sends_it_is_answered():
    out = played()
    assert [tool["name"] for tool in out["tools"]] == ["remember", "recall", "view", "forget"]
    assert all("detail" not in tool["input_schema"]["properties"] for tool in out["tools"])
    assert out["with_detail"].data["form"] == "id" and out["with_detail"].data["items"][0]["id"] == out["mug"]


def test_forget_by_the_looks_file_name_withdraws_what_the_agent_said_at_it_names_the_look_and_a_second_forget_says_how_to_undo():
    out = played()
    assert out["cone"] in out["before"].text and "No thing matches" in out["after"].text
    forgot = out["forgot"]
    assert forgot.error is None and forgot.data["forgot"] > 0 and forgot.data["kept"] >= 1 and forgot.data["look"] == out["looks"][1]
    assert "said at k1.png (observation" in forgot.text, "the reply names the look; the loop's pose stays"
    assert out["again"].error["error"] == "already_forgotten" and out["again"].error["allowed"] == [f"forget observation={forgot.data['observation']} to restore it"]


def test_recall_id_of_a_look_by_its_file_or_its_r_id_answers_the_legend_without_an_image():
    out = played()
    for reply in (out["by_id"], out["by_r_id"]):
        assert reply.error is None and reply.images == () and reply.text.splitlines()[-1].startswith("Annotations (as stated): ")
        assert "Files: k0.png (camera, image/png, " in reply.text and out["mug"] in reply.text and out["truck"] in reply.text


def test_near_self_lists_what_is_around_the_robots_latest_pose_and_self_with_what_and_a_radius_says_the_same():
    out = played()
    lines = out["near_self"].text.splitlines()
    assert lines[0] == "2 thing(s) within 3.5 m of that point, nearest first." and lines[1].startswith(out["truck"]), "the robot is 4 m ahead; the truck is 1 m behind it"
    said = out["self_what"].text.splitlines()
    assert out["self_what"].error is None and said[0] == "Normalized: self with what or radius_m became near {id: self}."
    assert said[1].startswith("1 thing(s) within 40 m of that point") and out["truck"] in said[2]


def test_a_what_of_alternatives_answers_the_best_matches_and_says_how_many_words_they_hold():
    out = played()
    assert out["alternatives"].text.splitlines()[0] == '1 thing(s) match 1 of 5 words of "tote crate mug shelving box".' and out["mug"] in out["alternatives"].text


def test_a_handle_comes_from_the_kind_the_name_stays_searchable_and_a_search_in_another_word_lists_what_is_remembered():
    out = played()
    assert out["sofa"].rsplit("-", 1)[0] == "sofa" and out["sofa"] in out["by_name"].text
    head, listed = out["couch"].text.splitlines()[:2]
    assert head == 'No thing matches "couch".' and listed.startswith("Only these ") and "thing(s) are remembered: " in listed
    assert f'{out["sofa"]} sofa "grey sofa right ahead"' in listed and out["mug"] in listed
    assert {"id": out["sofa"], "kind": "sofa", "name": "grey sofa right ahead"} in out["couch"].data["inventory"]["things"]


def test_a_hosts_hooks_are_answered_by_a_tool_the_agent_is_not_listed():
    out = played()
    assert "hook" not in [tool["name"] for tool in out["tools"]]
    assert out["before_compaction"].error is None and "only what the memory cannot" in out["before_compaction"].text
    said = json.loads(out["after_compaction"].text)["hookSpecificOutput"]
    assert said["hookEventName"] == "SessionStart" and said["additionalContext"].startswith("Memory brief from loci")
    assert next(line for line in out["brief"].text.splitlines() if line.startswith("Memory: ")) in said["additionalContext"], "the rest of a brief holds ages, which move"


def test_brief_beside_an_id_is_dropped_and_the_path_is_listed_in_the_text():
    out = played()
    assert out["brief_beside"].text.startswith("Normalized: brief dropped") and out["mug"] in out["brief_beside"].text
    track = next(line for line in out["path"].text.splitlines() if line.startswith("Track ("))
    assert track.startswith("Track (2 of 2 points, oldest first): ") and "(4.0, 0.0) yaw 0" in track
    assert json.loads(json.dumps(out["with_detail"].data))["form"] == "id"
