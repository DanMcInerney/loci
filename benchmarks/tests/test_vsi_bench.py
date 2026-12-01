"""vsi_bench: the VSI tier's runner on synthetic packages (no dataset, no decoder, no model). The profile's gates and choices need nothing
of the field loop; the plays (a scripted smoke through the real field server, the paid profile's invocation against a fake `claude`,
which is never the real one) run the field session. The loci arm's plays are e2e/test_vsi_loop.py's, against the real `loci serve`."""
from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from loci_bench import field_run, vsi_bench, vsi_package
from loci_bench.errors import BenchError

N = 12
ROWS = [{"id": 200 + i, "dataset": "scannet", "scene_name": "s", "question_type": "obj_appearance_order" if i % 2 else "object_counting",
         "question": f"Question {i}?", "ground_truth": "A" if i % 2 else "3", "options": ["A. a, b", "B. b, a"] if i % 2 else None}
        for i in range(14)]


@pytest.fixture(autouse=True)
def private_temp(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "temp"))


def frames(posed: bool) -> list[vsi_package.Keyframe]:
    pose = {"position_m": [0.0, 0.0, 1.0], "rotation_xyzw": [0.0, 0.0, 0.0, 1.0]}
    camera = {"w": 16, "h": 16, "fx": 20.0, "fy": 20.0, "cx": 8.0, "cy": 8.0}
    return [vsi_package.Keyframe(Image.fromarray(np.full((16, 16, 3), i * 9, np.uint8)), float(i), None,
                                 {**pose, "position_m": [i * 0.1, 0.0, 1.0]} if posed else None, camera if posed else None) for i in range(N)]


def subset_and_packages(tmp_path: Path) -> tuple[dict, Path]:
    """Three tiny packages (a posed home, a ScanNet and a ScanNet++ floor video) built as vsi_package builds them, with their markers,
    and the subset that names them."""
    root, tasks = tmp_path / "packages", []
    for rung, dataset, scene, posed in (("posed", "arkitscenes", "1", True), ("floor", "scannet", "2", False), ("floor", "scannetpp", "3", False)):
        capture = vsi_package.Capture(vsi_package.package_id(rung, scene), "x", frames(posed), scenario={"pose_frame": "p", "up": "+z"} if posed else {},
                                      visibility=None)
        ids = [r["id"] for r in ROWS]
        task = {"id": capture.id, "rung": rung, "split": "dev", "dataset": dataset, "scene": scene, "question_ids": ids, "core": ids[:8]}
        vsi_package.write(capture, ROWS, root, set(task["core"]), losses=[2, 5, 9])
        (root / capture.id / vsi_bench.KEY).write_text(vsi_bench.package_key(task, N), encoding="utf-8")
        tasks.append(task)
    return {"tasks": tasks}, root


def test_the_smoke_is_one_posed_home_and_one_floor_video_of_each_dataset_and_core_only_drops_the_rest():
    subset = {"tasks": [{"id": f"vsi-{r}-{d}-{n}", "rung": r, "split": "dev", "dataset": d, "question_ids": [1, 2, 3], "core": [1] if n else []}
                        for r, d, n in (("posed", "arkitscenes", 0), ("posed", "arkitscenes", 1), ("floor", "scannet", 1), ("floor", "scannetpp", 1))]
              + [{"id": "vsi-floor-held", "rung": "floor", "split": "held-out", "dataset": "scannet", "question_ids": [9], "core": [9]}]}
    assert [t["id"] for t in vsi_bench.choose(subset, "vsi-smoke")] == ["vsi-posed-arkitscenes-0", "vsi-floor-scannet-1", "vsi-floor-scannetpp-1"]
    assert len(vsi_bench.choose(subset, "vsi-run")) == 4 and len(vsi_bench.choose(subset, "vsi-run", "all")) == 5
    assert [t["id"] for t in vsi_bench.choose(subset, "vsi-run", "held-out")] == ["vsi-floor-held"]
    core = vsi_bench.choose(subset, "vsi-run", core_only=True)
    assert [t["id"] for t in core] == ["vsi-posed-arkitscenes-1", "vsi-floor-scannet-1", "vsi-floor-scannetpp-1"] and all(t["question_ids"] == [1] for t in core)


def test_packages_with_a_matching_marker_are_not_rebuilt_and_the_dataset_is_not_read(tmp_path):
    subset, packages = subset_and_packages(tmp_path)
    before = {p.name: (p / "questions.jsonl").stat().st_mtime_ns for p in packages.iterdir()}
    ids = vsi_bench.ensure(subset["tasks"], packages, data=tmp_path / "no-dataset", homes=tmp_path / "no-homes", keyframes=N)
    assert ids == [t["id"] for t in subset["tasks"]]
    assert before == {p.name: (p / "questions.jsonl").stat().st_mtime_ns for p in packages.iterdir()}
    stale = {**subset["tasks"][1], "core": []}                              # a package built for other core flags is stale: it needs the dataset
    with pytest.raises(BenchError) as raised:
        vsi_bench.ensure([stale], packages, data=tmp_path / "no-dataset", homes=None, keyframes=N)
    assert raised.value.code == "dataset_unreadable"


def test_a_profile_is_known_a_paid_one_needs_its_gates_and_a_split_needs_tasks(tmp_path):
    subset, packages = subset_and_packages(tmp_path)
    with pytest.raises(BenchError) as raised:
        vsi_bench.run("vsi-nope", ["loci"], out=tmp_path / "a", packages=packages, subset=subset, keyframes=N)
    assert raised.value.code == "unknown_profile" and raised.value.allowed == list(vsi_bench.PROFILES)
    with pytest.raises(BenchError) as raised:
        vsi_bench.run("vsi-run", ["loci"], out=tmp_path / "b", packages=packages, subset=subset, keyframes=N)
    assert raised.value.code == "paid_disabled"
    with pytest.raises(BenchError) as raised:
        vsi_bench.run("vsi-run", ["loci"], out=tmp_path / "c", packages=packages, subset=subset, keyframes=N, split="held-out", dry_run=True)
    assert raised.value.code == "no_tasks"
    assert not (tmp_path / "a").exists() and not (tmp_path / "b").exists()


def run_dirs(out: Path, plan: str, video: str) -> list[Path]:
    return sorted((out / plan / "runs" / f"{video}-s0").glob("*"))


def test_the_smoke_plays_the_arms_without_loci_through_the_real_server_and_the_report_pairs_every_question(tmp_path):
    subset, packages = subset_and_packages(tmp_path)
    data = tmp_path / "dataset"
    data.mkdir()
    other_scene = [dict(row, id=row["id"] + 100, scene_name="other") for row in ROWS]
    (data / "test.jsonl").write_text("\n".join(map(json.dumps, [*ROWS, *other_scene])), encoding="utf-8")
    (data / "pruned_ids.txt").write_text("", encoding="utf-8")
    done = vsi_bench.run("vsi-smoke", ["none", "context"], out=tmp_path / "out", packages=packages, subset=subset, keyframes=N, data=data)
    assert done["spent_usd"] == 0.0 and sorted(done["plans"]) == ["context", "loop"]
    assert all(r["status"] == "complete" for plan in done["plans"].values() for r in plan["runs"]), done
    report = json.loads((tmp_path / "out" / "report.json").read_text(encoding="utf-8"))
    assert sorted(report["arms"]) == ["context", "none"] and report["warnings"] == [] and report["baseline"] == "none"
    assert report["reference"]["constant"]["all"]["micro"] == 1.0
    for arm, block in report["arms"].items():
        assert block["all"]["n"] == 3 * 14 and block["core"]["n"] == 3 * 8, arm              # every row asked once, in chunks of 12
        assert block["calibration"]["answered"] == 1.0
    assert report["arms"]["none"]["core"]["micro"] == report["arms"]["context"]["core"]["micro"]      # the same blind answers
    for plan, trigger in (("loop", "after_loss"), ("context", "end")):                      # the loop arms answer after the last loss, context at the end
        folder = run_dirs(tmp_path / "out", plan, "vsi-floor-2")[0]
        asks = [json.loads(line) for line in (folder / "asks.jsonl").read_text(encoding="utf-8").splitlines()]
        assert {a["trigger"] for a in asks if a["questions"]} == {trigger} and [len(a["questions"]) for a in asks if a["questions"]] == [12, 2]
    transcript = (run_dirs(tmp_path / "out", "loop", "vsi-floor-2")[0] / "transcript.jsonl").read_text(encoding="utf-8")
    assert '"pose"' not in transcript and '\\"pose\\"' not in transcript                     # a pose-free packet carries no pose


def fake_claude(tmp_path, monkeypatch) -> None:
    """A fake `claude`: `auth status` reports the subscription org; as a session it writes an `end` row, reads the prompt and stops."""
    monkeypatch.setenv("LOCI_BENCH_ORG", "test-subscription")
    script = tmp_path / "bin" / "fake_claude.py"
    script.parent.mkdir()
    script.write_text("""import json, os, pathlib, sys
if sys.argv[1:2] == ["auth"]:
    print(json.dumps({"orgId": "test-subscription"}))
    sys.exit(0)
config = json.load(open(sys.argv[sys.argv.index("--mcp-config") + 1]))["mcpServers"]       # the run folder is the field server's last argument
run = pathlib.Path(config["field"]["args"][-1])
json.dump({"argv": sys.argv[1:], "servers": sorted(config)}, open(run / "launch.json", "w"))
sys.stdin.buffer.readline()
with (run / "steps.jsonl").open("a", encoding="utf-8") as stream:
    stream.write(json.dumps({"step": 11, "status": "end"}) + "\\n")
print(json.dumps({"type": "result", "subtype": "success", "session_id": "s", "num_turns": 1, "total_cost_usd": 0.02, "usage": {}}), flush=True)
""", encoding="utf-8")
    if sys.platform == "win32":
        launcher = script.parent / "claude.cmd"
        launcher.write_text(f'@"{sys.executable}" "{script}" %*\r\n', encoding="utf-8")
    else:
        launcher = script.parent / "claude"
        launcher.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n', encoding="utf-8")
        launcher.chmod(launcher.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", str(script.parent) + os.pathsep + os.environ["PATH"])


def test_a_dry_run_prints_the_haiku_high_invocation_of_every_arm_and_loses_nothing_in_context(tmp_path):
    subset, packages = subset_and_packages(tmp_path)
    dry = vsi_bench.run("vsi-run", ["loci", "context"], out=tmp_path / "b", packages=packages, subset=subset, keyframes=N, dry_run=True)
    for plan, mode in (("loop", "forced"), ("context", "off")):
        runs = dry["plans"][plan]["runs"]
        assert len(runs) == 3 and all(r["argv"][r["argv"].index("--model") + 1] == vsi_bench.DEFAULT_MODEL for r in runs)
        assert all(r["argv"][r["argv"].index("--effort") + 1] == "high" for r in runs)
        assert all(r["env"].get("DISABLE_AUTO_COMPACT") == "1" for r in runs)                   # auto compaction is off in both
        plan_value = json.loads((tmp_path / "b" / plan / "plan.json").read_text(encoding="utf-8"))
        assert plan_value["loss"]["mode"] == mode and plan_value["source"] == "recorded" and "perception" not in plan_value
    assert json.loads((tmp_path / "b" / "loop" / "plan.json").read_text(encoding="utf-8"))["runs"][0]["loss"]["after"] == [2, 5, 9, 10]   # declared, and one before the last keyframe (the rows' checkpoint)
    assert json.loads((tmp_path / "b" / "context" / "plan.json").read_text(encoding="utf-8"))["runs"][0]["loss"]["after"] == []


def test_a_paid_profile_against_a_fake_claude_runs_every_task_and_arm_and_keeps_the_budget(tmp_path, monkeypatch):
    fake_claude(tmp_path, monkeypatch)
    subset, packages = subset_and_packages(tmp_path)
    done = vsi_bench.run("vsi-run", ["loci"], out=tmp_path / "paid", packages=packages, subset=subset, keyframes=N, allow_paid=True,
                         budget_usd=5.0, model="claude-haiku-5-5", effort="high")
    runs = done["plans"]["loop"]["runs"]
    assert len(runs) == 3 and {r["status"] for r in runs} == {"complete"}, runs
    assert done["spent_usd"] == pytest.approx(0.06)
    launch = json.loads(next((tmp_path / "paid" / "loop" / "runs").glob("*/loci/launch.json")).read_text(encoding="utf-8"))
    assert launch["argv"][launch["argv"].index("--effort") + 1] == "high"
    assert launch["servers"] == ["field", "loci"]                                           # loci is a second server beside the field's
    meta = json.loads(next((tmp_path / "paid" / "loop" / "runs").glob("*/loci/run.json")).read_text(encoding="utf-8"))
    assert meta["loss"]["after"] == [2, 5, 9, 10] and meta["model"] == "claude-haiku-5-5" and meta["effort"] == "high"


def test_each_paid_run_carries_the_profiles_ceiling_unless_one_is_named(tmp_path):
    """Opus medium's runs passed the profile's $1.50 and were cut off (FINDINGS, 17 October): `run_usd` raises it."""
    subset, packages = subset_and_packages(tmp_path)
    for out, run_usd, want in (("a", None, vsi_bench.PROFILES["vsi-run"]["run_usd"]), ("b", 3.0, 3.0)):
        dry = vsi_bench.run("vsi-run", ["loci"], out=tmp_path / out, packages=packages, subset=subset, keyframes=N, dry_run=True,
                            run_usd=run_usd)
        argv = dry["plans"]["loop"]["runs"][0]["argv"]
        assert float(argv[argv.index("--max-budget-usd") + 1]) == want


def test_a_paid_run_bills_only_the_org_it_names(tmp_path, monkeypatch):
    """`claude auth status` must show the org the run names: the configured org refuses another login, and an explicit `org=` overrides it."""
    fake_claude(tmp_path, monkeypatch)
    subset, packages = subset_and_packages(tmp_path)
    other = "00000000-0000-0000-0000-000000000000"
    monkeypatch.setattr(field_run, "auth_org", lambda *a, **k: other)
    with pytest.raises(BenchError) as refused:
        vsi_bench.run("vsi-run", ["loci"], out=tmp_path / "a", packages=packages, subset=subset, keyframes=N, allow_paid=True,
                      budget_usd=5.0)
    assert refused.value.code == "wrong_org"
    done = vsi_bench.run("vsi-run", ["loci"], out=tmp_path / "b", packages=packages, subset=subset, keyframes=N, allow_paid=True,
                         budget_usd=5.0, org=other)
    assert {r["status"] for r in done["plans"]["loop"]["runs"]} == {"complete"}
