"""The SpatiotemporalBench memory SPECs (benchmarks/stbench/spec.py): one per arm that has a memory: `loci` (stage 1b: the feed records each
frame as the loop, the agent's server annotates), `loci-s1` (stage 1: the agent writes every look) and `tape`, and none with a prompt or a
carry, so that the server's own instructions are all the agent is told of its memory. `none` is the reference agent with no SPEC. The
benchmark reads a SPEC with `codex_memory.load`; its checks (and the whole arm against the benchmark's own runner) are
e2e/test_stbench_plug.py's."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

SPEC_PY = Path(__file__).resolve().parents[1] / "stbench" / "spec.py"
FEED_PY = SPEC_PY.with_name("frames_feed.py")


def _spec_module():
    module = importlib.util.spec_from_file_location("stbench_spec", SPEC_PY)
    loaded = importlib.util.module_from_spec(module)
    module.loader.exec_module(loaded)
    return loaded


def test_the_loci_arm_serves_the_agents_recorded_role_and_has_the_feed_record_the_frames_into_the_same_store():
    # Contract (AFTER-THE-KILL-RULE §10.2): the agent's server is `loci serve {store} --recorded --model {model}` (no files folder: the place
    # holds the frames), the frames feed is `sense` with `--record {store}` (the loop's recording, into that very store), and nothing else (no
    # prompt, no carry, no --producer). Regression caught: a leftover prompt or carry, the agent's server still serving the full stage 1 tools,
    # a feed that does not record or records into another place than the one the agent opens.
    spec = _spec_module().spec(Path("PY"), "loci")
    assert spec == {"name": "loci", "sense": ["PY", str(FEED_PY), "{store}-frames", "--record", "{store}"],
                    "serve": ["PY", "-m", "loci.cli", "serve", "{store}", "--recorded", "--model", "{model}"]}


def test_the_stage_1_arm_keeps_stage_1s_spec_under_the_same_server_name():
    # Contract: `--arm loci-s1` is stage 1's SPEC as it was: `loci serve {store} --files {store}-frames --model {model}` over the plain feed,
    # still named `loci` (the name is the server's, which the model's tools carry). Regression caught: the 1b change leaking into it.
    spec = _spec_module().spec(Path("PY"), "loci-s1")
    assert spec == {"name": "loci", "sense": ["PY", str(FEED_PY), "{store}-frames"],
                    "serve": ["PY", "-m", "loci.cli", "serve", "{store}", "--files", "{store}-frames", "--model", "{model}"]}


def test_the_tape_arm_serves_the_baseline_over_the_same_frames_folder():
    spec = _spec_module().spec(Path("PY"), "tape")
    assert spec == {"name": "tape", "sense": ["PY", str(FEED_PY), "{store}-frames"],
                    "serve": ["PY", "-m", "loci_bench.tape", "serve", "{store}", "--frames", "{store}-frames"]}


@pytest.mark.parametrize("arm, flag", [("loci-s1", "--files"), ("tape", "--frames")])
def test_the_folder_the_feed_fills_is_the_folder_the_memory_opens(arm, flag):
    # Contract: one folder, named the same way in `serve` and `sense`, a sibling of the store. Regression caught: the two drifting apart,
    # which leaves a green arm whose memory opens an empty folder while the feed fills another. (The 1b arm's agent opens no folder: the
    # feed's `--record` store is the one place both servers share, pinned above.)
    spec = _spec_module().spec(Path("PY"), arm)
    opened = spec["serve"][spec["serve"].index(flag) + 1]
    assert opened == spec["sense"][-1] == "{store}-frames" and opened.startswith("{store}") and opened != "{store}"
    assert set(spec) == {"name", "serve", "sense"}


def test_there_is_no_spec_for_none_because_it_is_the_reference_agent():
    with pytest.raises(ValueError, match="none is the reference agent"):
        _spec_module().spec(Path("PY"), "none")


@pytest.mark.parametrize("arm", ["loci", "loci-s1", "tape"])
def test_the_script_writes_the_arms_spec_as_json(tmp_path, capsys, arm):
    out = tmp_path / "spec.json"
    assert _spec_module().main([str(out), "--arm", arm]) == 0
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written["name"] == ("tape" if arm == "tape" else "loci") and written["serve"][1:3] == ["-m", "loci_bench.tape" if arm == "tape" else "loci.cli"]
    assert written["sense"][1] == str(FEED_PY) and Path(written["sense"][1]).is_file()
    assert capsys.readouterr().out.strip() == str(out)
