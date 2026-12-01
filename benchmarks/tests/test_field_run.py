"""T3 field missions' runner (FIELD-MISSIONS.md §6; field_run.py): the plan's keys (source, loss, profile, code identity), the
gates before any paid run, the budget ledger, the rule that a session is never retried, a subset of runs, the two servers a run
plays and the neutral folders it moves into the run folder. The session
itself is test_field_driver's. Never starts the real claude: a fake `claude` on PATH stands in where a process is needed."""
from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import threading
from datetime import UTC, datetime
from pathlib import Path

import pytest

from loci_bench import field_arms, field_driver, field_run
from loci_bench.errors import BenchError
from loci_bench.field_types import Scenario

FIXTURES = Path(__file__).resolve().parent / "fixtures"
ORG = "11111111-2222-3333-4444-555555555555"
ARM = {"name": "loci", "loci": True, "loss": True}
NONE = {"name": "none", "loci": False, "loss": True}


@pytest.fixture(autouse=True)
def private_temp(tmp_path, monkeypatch):
    """A paid session's neutral folder is made under the temp directory: this test's own, never shared or left in the real one."""
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "temp"))


def scenario(steps: int = 40) -> Scenario:
    return Scenario(template="scout_follow", seed=1, steps=steps, mission="Find the person in a red top",
                    body="a wheeled robot", robot={}, world={})


def fake_claude(tmp_path, monkeypatch, body: str) -> None:
    """A `claude` on PATH that runs the python BODY (stdin is the prompt) instead of the real CLI."""
    script = tmp_path / "bin" / "fake_claude.py"
    script.parent.mkdir()
    script.write_text(body, encoding="utf-8")
    if sys.platform == "win32":
        launcher = script.parent / "claude.cmd"
        launcher.write_text(f'@"{sys.executable}" "{script}" %*\r\n', encoding="utf-8")
    else:
        launcher = script.parent / "claude"
        launcher.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n', encoding="utf-8")
        launcher.chmod(launcher.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", str(script.parent) + os.pathsep + os.environ["PATH"])


def auth_reporting(org: str) -> str:
    return f"import json\nprint(json.dumps({{'loggedIn': True, 'orgId': {org!r}}}))\n"


def write_plan(out: Path, harness: str = "claude-code") -> dict:
    plan = {"schema_version": 1, "harness": harness, "model": "claude-haiku-4-5", "effort": "default",
            "steps": 40, "chatter": "off", "long": False, "source": "sim", "profile": None,
            "loss": {"mode": "auto", "after": [], "compact_tokens": 25_000}, "code": field_run.code_identity(),
            "arms": {}, "runs": []}
    out.mkdir(parents=True, exist_ok=True)
    (out / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    return plan


# --- the gates and the ledger -------------------------------------------------------------------------------------------

def test_a_paid_run_is_refused_without_allow_paid_and_without_a_budget(tmp_path):
    """The opt-in and a positive dollar budget are checked before anything is prepared or started."""
    write_plan(tmp_path)
    with pytest.raises(BenchError) as raised:
        field_run.run_all(tmp_path, budget_usd=5.0)
    assert raised.value.code == "paid_disabled"
    for budget in (None, 0.0):
        with pytest.raises(BenchError) as raised:
            field_run.run_all(tmp_path, allow_paid=True, budget_usd=budget)
        assert raised.value.code == "budget_required"


def test_a_paid_run_requires_a_configured_org(tmp_path, monkeypatch):
    monkeypatch.delenv("LOCI_BENCH_ORG", raising=False)
    fake_claude(tmp_path, monkeypatch, auth_reporting(ORG))
    write_plan(tmp_path / "out")
    with pytest.raises(BenchError) as raised:
        field_run.run_all(tmp_path / "out", allow_paid=True, budget_usd=5.0)
    assert raised.value.code == "org_required"


def test_a_paid_run_is_refused_when_claude_is_logged_into_another_org(tmp_path, monkeypatch):
    """Billing must land on the subscription org: `claude auth status` showing any other org stops the run."""
    fake_claude(tmp_path, monkeypatch, auth_reporting("some-other-org"))
    write_plan(tmp_path / "out")
    with pytest.raises(BenchError) as raised:
        field_run.run_all(tmp_path / "out", allow_paid=True, budget_usd=5.0, expected_org=ORG)
    assert raised.value.code == "wrong_org" and ORG in raised.value.allowed


def test_a_paid_run_passes_the_gates_when_the_org_matches(tmp_path, monkeypatch):
    """The refusal above is about the org and nothing else: the right org (here with no runs planned) is let through."""
    fake_claude(tmp_path, monkeypatch, auth_reporting(ORG))
    write_plan(tmp_path / "out")
    result = field_run.run_all(tmp_path / "out", allow_paid=True, budget_usd=5.0, expected_org=ORG)
    assert result == {"dry_run": False, "spent_usd": 0.0, "runs": []}


def test_the_org_check_runs_under_the_environment_the_session_bills_from(tmp_path, monkeypatch):
    """`claude auth status` must see what the session sees: the desktop host's ANTHROPIC_BASE_URL and CLAUDE_CODE_* variables
    (which the session's isolation strips) and an API key would show another login than the one that is billed."""
    probe = ("import json, os\n"
             "json.dump(sorted(os.environ), open(os.path.join(os.path.dirname(__file__), 'auth_env.json'), 'w'))\n"
             f"print(json.dumps({{'orgId': {ORG!r}}}))\n")
    fake_claude(tmp_path, monkeypatch, probe)
    for name in ("ANTHROPIC_BASE_URL", "CLAUDE_CODE_ORGANIZATION_UUID", "ANTHROPIC_API_KEY"):
        monkeypatch.setenv(name, "host")
    assert field_run.auth_org() == ORG
    seen = json.loads((tmp_path / "bin" / "auth_env.json").read_text(encoding="utf-8"))
    assert not {"ANTHROPIC_BASE_URL", "CLAUDE_CODE_ORGANIZATION_UUID", "ANTHROPIC_API_KEY"} & set(seen)


def test_the_budget_reserves_before_launch_and_never_over_commits_across_workers():
    """Ten workers asking for 0.3 of a 1.0 budget: three hold reservations at once and the other seven wait (never more than
    the total is committed); as runs settle at their real cost (0.05) the waiters go ahead, so all ten run and 0.5 is spent.
    Unknown cost keeps the whole reservation."""
    import time

    budget, granted, release = field_run.Budget(1.0), [], threading.Event()

    def work():
        granted.append(budget.reserve(0.3))
        release.wait()
        budget.settle(0.3, 0.05)

    threads = [threading.Thread(target=work) for _ in range(10)]
    for t in threads:
        t.start()
    time.sleep(0.3)
    assert granted == [True] * 3 and budget.running == 3 and budget.spent == pytest.approx(0.9)
    release.set()
    for t in threads:
        t.join(10)
    assert granted == [True] * 10 and budget.spent == pytest.approx(0.5) and budget.running == 0
    assert budget.reserve(0.3)
    budget.settle(0.3, None)
    assert budget.spent == pytest.approx(0.8)


ITEM = {"id": "scout_follow-s1/loci", "template": "scout_follow", "seed": 1, "arm": "loci",
        "dir": "runs/scout_follow-s1/loci"}
OPTS = {"run_usd": 0.5, "run_seconds": 30.0, "arms": {}}


def test_a_launch_that_would_pass_the_budget_is_skipped_and_leaves_no_folder(tmp_path):
    """The ledger stops launching: with 0.9 of 1.0 spent a 0.5 run is skipped before its folder is even made."""
    plan = write_plan(tmp_path)
    result = field_run._execute(tmp_path, plan, ITEM, field_run.Budget(1.0, 0.9), OPTS)
    assert result == {"id": ITEM["id"], "status": "skipped", "why": "budget"}
    assert not (tmp_path / ITEM["dir"]).exists()


@pytest.mark.parametrize("status", ["complete", "incomplete", "failed", "running"])
def test_a_session_that_ran_is_never_run_again(tmp_path, status):
    """A paid session is never retried, a killed one (`running`) included: it may already have spent money."""
    plan = write_plan(tmp_path)
    folder = tmp_path / ITEM["dir"]
    folder.mkdir(parents=True)
    (folder / "run.json").write_text(json.dumps({"status": status}), encoding="utf-8")
    budget = field_run.Budget(1.0)
    result = field_run._execute(tmp_path, plan, ITEM, budget, OPTS)
    assert result["status"] == "skipped" and status in result["why"] and budget.spent == 0.0


def test_a_failure_before_the_session_frees_its_reservation_and_the_run_is_tried_again(tmp_path):
    """A run that cannot even be prepared (here an unknown template) spent $0: its reservation is returned at once, its
    run.json says `prepare_failed` (not a finished status), and the next invocation tries it again from nothing."""
    plan = write_plan(tmp_path)
    item = {**ITEM, "template": "no_such_template", "id": "no_such_template-s1/loci", "dir": "runs/no_such_template-s1/loci"}
    budget = field_run.Budget(1.0)
    opts = {**OPTS, "arms": {"loci": ARM}}
    first = field_run._execute(tmp_path, plan, item, budget, opts)
    assert first["status"] == "prepare_failed" and budget.spent == 0.0
    assert json.loads((tmp_path / item["dir"] / "run.json").read_text(encoding="utf-8"))["status"] == "prepare_failed"
    second = field_run._execute(tmp_path, plan, item, budget, opts)
    assert second["status"] == "prepare_failed" and budget.spent == 0.0


def test_what_an_earlier_invocation_may_have_spent_counts_against_the_budget():
    """A killed session (`running`, no usage) may have spent up to its ceiling and counts as the ceiling; a recorded cost
    counts as itself; a run that never launched counts nothing."""
    assert field_run._spent({"status": "running"}, 1.5) == 1.5
    assert field_run._spent({"status": "failed", "usage": {"tokens": None, "dollars": None}}, 1.5) == 1.5
    assert field_run._spent({"status": "complete", "usage": {"dollars": 0.2}}, 1.5) == 0.2
    assert field_run._spent({"status": "prepare_failed", "usage": {"tokens": None, "dollars": 0.0}}, 1.5) == 0.0
    assert field_run._spent({}, 1.5) == 0.0


# --- plan --------------------------------------------------------------------------------------------------------------

def test_plan_refuses_a_long_run_without_long_and_an_existing_output(tmp_path):
    """Over 100 steps is a long test (explicit opt-in), and results are never overwritten: a folder holding a plan is refused,
    while one holding only field_bench's bench.json is not a result and is planned into. Regression: any existing folder was
    refused, so `field_bench run` (which writes bench.json first) could never plan its runs."""
    kwargs = {"harness_name": "scripted", "steps": 101}
    with pytest.raises(BenchError) as raised:
        field_run.plan(tmp_path / "a", ["scout_follow"], [1], ["loci"], **kwargs)
    assert raised.value.code == "long_test" and "--long" in raised.value.allowed
    (tmp_path / "taken").mkdir()
    (tmp_path / "taken" / "plan.json").write_text("{}", encoding="utf-8")
    with pytest.raises(BenchError) as raised:
        field_run.plan(tmp_path / "taken", ["scout_follow"], [1], ["loci"], harness_name="scripted")
    assert raised.value.code == "already_exists"
    assert not (tmp_path / "a").exists()
    (tmp_path / "bench").mkdir()
    (tmp_path / "bench" / "bench.json").write_text("{}", encoding="utf-8")
    field_run.plan(tmp_path / "bench", ["scout_follow"], [1], ["loci"], harness_name="scripted")
    assert (tmp_path / "bench" / "plan.json").is_file()


def test_plan_refuses_an_unknown_template_before_writing_anything(tmp_path):
    """A typo in --templates would otherwise fail every run at launch; it is refused at plan time with the real names."""
    with pytest.raises(BenchError) as raised:
        field_run.plan(tmp_path / "a", ["scout_fllow"], [1], ["loci"], harness_name="scripted")
    assert raised.value.code == "unknown_template" and "scout_follow" in raised.value.allowed
    assert not (tmp_path / "a").exists()


def test_seed_ranges_expand_to_a_sorted_set():
    """`1-3,7` is seeds 1, 2, 3 and 7, and a repeated seed is one run."""
    assert field_run._seeds("1-3,7,2") == [1, 2, 3, 7]
    with pytest.raises(BenchError):
        field_run._seeds("one")


# --- the run folder ---

def test_prepare_writes_the_run_folder_and_the_neutral_frames_folder_and_no_place(tmp_path):
    """BUILD-PLAN §5: run.json names the neutral `frames_dir` (created: the loci server checks it at start) and `place_dir` (not
    created: `loci serve` makes the place); the run folder holds no place, frames or notes of its own; a folder is never prepared
    twice; a leftover of a crashed run of the same path is cleared."""
    entry = field_run._e2e("field_entry")
    neutral = field_driver.neutral_dir(tmp_path / "loci")
    (neutral / "place").mkdir(parents=True)
    (neutral / "place" / "stale.txt").write_text("x", encoding="utf-8")
    folder = entry.prepare(tmp_path / "loci", scenario(), ARM)
    meta = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    assert meta["status"] == "prepared" and "perception" not in meta and meta["arm"] == "loci"
    assert meta["frames_dir"] == (neutral / "frames").as_posix() and meta["place_dir"] == (neutral / "place").as_posix()
    assert (neutral / "frames").is_dir() and list((neutral / "frames").iterdir()) == [] and not (neutral / "place").exists()
    assert sorted(p.name for p in folder.iterdir()) == ["arm.json", "run.json", "scenario.json"]
    assert json.loads((folder / "arm.json").read_text(encoding="utf-8")) == ARM and Scenario.load(folder / "scenario.json") == scenario()
    with pytest.raises(FileExistsError):
        entry.prepare(tmp_path / "loci", scenario(), ARM)


def test_prepare_anchors_the_runs_world_clock_to_the_wall_clock_now_unless_given_one(tmp_path):
    """run.json's `anchor` is the world time the simulator's clock starts at: the wall clock at preparation to the second (a world
    happening now, as a robot's is), or the time a test gives, which is kept as given; a time that cannot be read is refused
    before any folder is made. The anchor is not in scenario.json, which stays the same for every run of a task."""
    entry = field_run._e2e("field_entry")
    before = datetime.now(UTC).replace(microsecond=0)
    default = entry.prepare(tmp_path / "now", scenario(), ARM)
    after = datetime.now(UTC)
    anchor = datetime.fromisoformat(json.loads((default / "run.json").read_text(encoding="utf-8"))["anchor"])
    assert before <= anchor <= after and anchor.microsecond == 0
    given = entry.prepare(tmp_path / "given", scenario(), ARM, anchor="2026-10-18T09:30:00Z")
    assert json.loads((given / "run.json").read_text(encoding="utf-8"))["anchor"] == "2026-10-18T09:30:00Z"
    assert "anchor" not in (default / "scenario.json").read_text(encoding="utf-8")
    with pytest.raises(BenchError) as error:
        entry.prepare(tmp_path / "bad", scenario(), ARM, anchor="yesterday")
    assert error.value.code == "invalid_time" and not (tmp_path / "bad").exists()


# --- the plan's new keys ------------------------------------------------------------------------------------------------

def head() -> str:
    """This checkout's HEAD, read here independently of the runner (what the code hash is is test_field_code's)."""
    root = Path(__file__).resolve().parents[2]
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, check=True).stdout.decode().strip()


def test_the_plan_records_source_loss_profile_and_the_identity_of_the_code(tmp_path):
    """plan.json gains `source` (sim by default), `loss` {mode, after, compact_tokens}, `profile` and `code` {rev, dirty_sha256}:
    the rev is the checkout's HEAD and the hash is `code_identity()`'s, so a paid run can tell the code changed."""
    value = field_run.plan(tmp_path / "a", ["scout_follow"], [1], ["none"], harness_name="scripted", steps=24,
                           loss="forced", loss_after=[21, 7, 14], profile="quick")
    assert json.loads((tmp_path / "a" / "plan.json").read_text(encoding="utf-8")) == value
    assert value["source"] == "sim" and value["profile"] == "quick"
    assert value["loss"] == {"mode": "forced", "after": [7, 14, 21], "compact_tokens": 0}
    assert value["code"] == field_run.code_identity() and value["code"]["rev"] == head()
    assert "compact_tokens" not in value                  # one home for the threshold: loss
    assert field_run.plan(tmp_path / "b", ["scout_follow"], [1], ["none"], harness_name="scripted")["profile"] is None


def test_a_plan_with_no_loss_given_is_auto_for_claude_code_and_off_for_the_scripted_agent(tmp_path, capsys):
    """Regression (final review M6): the scripted harness defaulted to `auto`, which it never plays, so a scripted plan silently
    lost no context. Left out, the loss is `auto` for a paid session (Claude Code's own) and `off` for the scripted agent, in
    the python call and on the command line alike; a given loss is never replaced."""
    arms = ["none"]
    scripted = field_run.plan(tmp_path / "s", ["scout_follow"], [1], arms, harness_name="scripted")
    paid = field_run.plan(tmp_path / "p", ["scout_follow"], [1], arms, harness_name="claude-code")
    assert scripted["loss"] == {"mode": "off", "after": [], "compact_tokens": 0}
    assert paid["loss"] == {"mode": "auto", "after": [], "compact_tokens": 25_000}
    assert field_run.main(["plan", "--templates", "scout_follow", "--seeds", "1", "--arms", "none", "--out", str(tmp_path / "c")]) == 0
    capsys.readouterr()
    assert json.loads((tmp_path / "c" / "plan.json").read_text(encoding="utf-8"))["loss"]["mode"] == "off"
    with pytest.raises(SystemExit):
        field_run.main(["run", "--out", str(tmp_path / "c"), "--forget-every", "5"])           # the flag is gone


@pytest.mark.parametrize(("mode", "after"), [
    ("forced", []),                                        # a forced loss without steps
    ("auto", [7]),                                         # steps without a forced loss
    ("forced", [10]),                                      # a pause after the last step cannot happen
    ("forced", [0]),
    ("sometimes", []),
])
def test_plan_refuses_a_loss_that_cannot_be_played_and_writes_nothing(tmp_path, mode, after):
    """The loss steps are checked at plan time: each must be a step the session can pause after (1 to steps - 1), and only a
    forced loss has them."""
    with pytest.raises(BenchError) as raised:
        field_run.plan(tmp_path / "a", ["scout_follow"], [1], ["none"], harness_name="scripted", steps=10, loss=mode,
                       loss_after=after)
    assert raised.value.code == "invalid_config"
    assert not (tmp_path / "a").exists()


def test_the_loss_off_is_planned_and_an_unknown_source_or_profile_is_refused(tmp_path):
    """`off` stores no threshold; an unknown source or profile is refused before anything is written."""
    off = field_run.plan(tmp_path / "off", ["scout_follow"], [1], ["none"], harness_name="scripted", loss="off")
    assert off["loss"] == {"mode": "off", "after": [], "compact_tokens": 0}
    for kwargs in ({"source": "dreamt"}, {"profile": "huge"}):
        with pytest.raises(BenchError) as raised:
            field_run.plan(tmp_path / "bad", ["scout_follow"], [1], ["none"], harness_name="scripted", **kwargs)
        assert raised.value.code == "invalid_config"
    assert not (tmp_path / "bad").exists()


def test_a_recorded_plan_takes_package_ids_their_keyframes_as_steps_and_their_checkpoints_as_the_forced_losses(tmp_path):
    """For `source: recorded` the templates are package ids and the seed is 0; a task's steps are its package's keyframes (six) and
    a forced loss pauses one step before each question's checkpoint (the questions are after frames 2, 4 and 5: steps 1, 3 and 4), per
    run, whatever --steps says. The folder the packages came from is recorded for the server."""
    value = field_run.plan(tmp_path / "rec", ["package-mini"], [0], ["none"], harness_name="scripted", steps=99,
                           source="recorded", loss="forced", packages=FIXTURES)
    [item] = value["runs"]
    assert item["id"] == "package-mini-s0/none" and item["seed"] == 0 and item["steps"] == 6
    assert item["loss"] == {"mode": "forced", "after": [1, 3, 4], "compact_tokens": 0}
    assert value["source"] == "recorded" and value["steps"] is None and Path(value["packages"]) == FIXTURES
    assert field_run._loss(value, item, NONE)["after"] == [1, 3, 4]
    scenario = field_run._scenario(value, item, NONE)
    assert (scenario.template, scenario.steps, scenario.world) == ("package-mini", 6, {"source": "recorded", "package": "package-mini"})
    assert scenario.asks["after_loss"]["max"] == 3
    context = {"name": "context", "loci": False, "loss": False}                 # an arm that keeps its context plays no loss
    assert field_run._loss(value, item, context) == field_run.OFF and "after_loss" not in field_run._scenario(value, item, context).asks


def test_a_recorded_plan_refuses_what_a_package_cannot_take(tmp_path):
    """An unknown package is refused at plan time with the packages there are; a seed other than 0 and loss steps of one's own are
    refused (they come from the package); nothing is written."""
    kwargs = {"harness_name": "scripted", "source": "recorded", "packages": FIXTURES}
    with pytest.raises(BenchError) as raised:
        field_run.plan(tmp_path / "a", ["no-such-package"], [0], ["none"], **kwargs)
    assert raised.value.code == "unknown_package" and "package-mini" in raised.value.allowed
    for bad in ({"seeds": [1]}, {"seeds": [0], "loss": "forced", "loss_after": [2]}):
        args = {"seeds": [0], **bad}
        with pytest.raises(BenchError) as raised:
            field_run.plan(tmp_path / "a", ["package-mini"], args.pop("seeds"), ["none"], **kwargs, **args)
        assert raised.value.code == "invalid_config"
    assert not (tmp_path / "a").exists()


def test_a_recorded_run_is_prepared_with_its_own_loss_and_its_package_folder_in_run_json(tmp_path, monkeypatch):
    """The scripted harness plays the run through `_execute`: the folder is prepared from the package (run.json names its folder for
    the server) and carries the run's own forced-loss steps, which the scripted agent is given as `losses`."""
    from loci_bench import field_scripted
    calls = []
    monkeypatch.setattr(field_scripted, "run", lambda run_dir, argv, loci, arm, *rest, **named: calls.append((loci, rest)) or {})
    out = tmp_path / "rec"
    value = field_run.plan(out, ["package-mini"], [0], ["none"], harness_name="scripted", source="recorded", loss="forced",
                           packages=FIXTURES)
    [item] = value["runs"]
    result = field_run._execute(out, value, item, None, {**OPTS, "arms": {"none": field_arms.load("none")}})
    assert result["status"] == "complete", result
    meta = json.loads((out / item["dir"] / "run.json").read_text(encoding="utf-8"))
    assert meta["loss"]["after"] == [1, 3, 4] and meta["source"] == "recorded" and Path(meta["package_dir"]) == FIXTURES
    assert (out / item["dir"] / "frames").is_dir() and not field_driver.neutral_dir(out / item["dir"]).joinpath("frames").exists()
    assert calls == [(None, ([1, 3, 4], "ideal"))]


def test_the_cli_plans_a_forced_loss_from_its_flags(tmp_path, capsys):
    """`plan --loss forced --loss-after 7,14,21 --source sim --profile quick` reaches plan.json as written; a malformed
    step list is a refusal (exit status 2), not a traceback."""
    out = tmp_path / "cli"
    assert field_run.main(["plan", "--templates", "scout_follow", "--seeds", "1", "--arms", "none", "--steps", "24",
                           "--loss", "forced", "--loss-after", "7,14,21", "--source", "sim", "--profile", "quick",
                           "--out", str(out)]) == 0
    capsys.readouterr()
    value = json.loads((out / "plan.json").read_text(encoding="utf-8"))
    assert value["loss"] == {"mode": "forced", "after": [7, 14, 21], "compact_tokens": 0} and value["profile"] == "quick"
    assert field_run.main(["plan", "--templates", "scout_follow", "--seeds", "1", "--arms", "none", "--loss", "forced",
                           "--loss-after", "seven", "--out", str(tmp_path / "bad")]) == 2


def test_the_scripted_agent_forgets_at_the_planned_loss_steps_and_only_there(tmp_path, monkeypatch):
    """The scripted harness takes the plan's forced-loss steps as `losses` (the schedule a live run is paused at); with no
    forced loss it passes none; the writer preset rides along (ideal unless the plan says otherwise); loci's argv goes with an arm
    that has loci (the real `loci serve` on the neutral folders, in the role the source's pose gives it: `recorded` here) and None with one
    that has not."""
    from loci_bench import field_scripted
    calls = []
    monkeypatch.setattr(field_scripted, "run", lambda run_dir, field, loci, arm, *rest, **named: calls.append((field, loci, rest)) or {})
    (tmp_path / "scenario.json").write_text(scenario().to_json(), encoding="utf-8")
    field_run._scripted(tmp_path, ARM, {"mode": "forced", "after": [7, 14], "compact_tokens": 0})
    field_run._scripted(tmp_path, NONE, {"mode": "off", "after": [], "compact_tokens": 0}, "noisy")
    server = field_driver.server_argv(tmp_path)
    assert calls == [(server, field_driver.loci_argv(tmp_path, "scripted", field_arms.RECORDED), ([7, 14], "ideal")), (server, None, ([], "noisy"))]
    assert calls[0][1][:4] == [sys.executable, "-m", "loci.cli", "serve"] and "--perception" not in server


def test_the_plans_drift_and_writer_are_recorded_and_reach_each_runs_json_and_the_scripted_agent(tmp_path, monkeypatch):
    """`drift` (odometry metres per metre) and `writer` are plan dials: ideal and 0 unless given, copied into plan.json and into the
    run.json of every played run (where the server reads the drift), and the scripted harness plays with the plan's writer."""
    from loci_bench import field_scripted
    calls = []
    monkeypatch.setattr(field_scripted, "run", lambda run_dir, argv, loci, arm, *rest, **named: calls.append(rest) or {})
    plain = field_run.plan(tmp_path / "plain", ["scout_follow"], [1], ["none"], harness_name="scripted")
    assert plain["drift"] == 0.0 and plain["writer"] == "ideal"
    out = tmp_path / "dials"
    value = field_run.plan(out, ["scout_follow"], [1], ["none"], harness_name="scripted", drift=0.02, writer="noisy")
    assert json.loads((out / "plan.json").read_text(encoding="utf-8"))["drift"] == 0.02 and value["writer"] == "noisy"
    [item] = value["runs"]
    result = field_run._execute(out, value, item, None, {**OPTS, "arms": {"none": field_arms.load("none")}})
    assert result["status"] == "complete", result
    meta = json.loads((out / item["dir"] / "run.json").read_text(encoding="utf-8"))
    assert meta["drift"] == 0.02 and meta["writer"] == "noisy" and calls == [([], "noisy")]


@pytest.mark.parametrize(("bad", "where"), [({"drift": -0.01}, "drift"), ({"drift": float("nan")}, "drift"), ({"drift": "0.02"}, "drift"),
                                            ({"writer": "sloppy"}, "writer")])
def test_a_drift_or_writer_that_cannot_be_played_is_refused_and_nothing_is_written(tmp_path, bad, where):
    """A negative or non-numeric drift and an unknown writer preset are refused at plan time, naming the dial."""
    with pytest.raises(BenchError) as raised:
        field_run.plan(tmp_path / "a", ["scout_follow"], [1], ["none"], harness_name="scripted", **bad)
    assert raised.value.code == "invalid_config" and raised.value.where == where
    assert not (tmp_path / "a").exists()


def test_the_cli_takes_drift_and_writer_flags(tmp_path, capsys):
    """`plan --drift 0.02 --writer noisy` reaches plan.json; an unknown writer is an argparse refusal."""
    out = tmp_path / "cli"
    assert field_run.main(["plan", "--templates", "scout_follow", "--seeds", "1", "--arms", "none", "--drift", "0.02",
                           "--writer", "noisy", "--out", str(out)]) == 0
    capsys.readouterr()
    value = json.loads((out / "plan.json").read_text(encoding="utf-8"))
    assert value["drift"] == 0.02 and value["writer"] == "noisy"
    with pytest.raises(SystemExit):
        field_run.main(["plan", "--templates", "scout_follow", "--seeds", "1", "--arms", "none", "--writer", "sloppy",
                        "--out", str(tmp_path / "bad")])


def test_there_is_no_perception_dial_any_more(tmp_path, capsys):
    """Packets always carry the image: plan.json has no `perception`, plan() takes none and the command line has no --perception
    (a recorded plan is images only by its nature)."""
    kwargs = {"harness_name": "scripted", "source": "recorded", "packages": FIXTURES}
    assert "perception" not in field_run.plan(tmp_path / "a", ["package-mini"], [0], ["none"], **kwargs)
    assert "perception" not in field_run.plan(tmp_path / "b", ["scout_follow"], [1], ["none"], harness_name="scripted")
    with pytest.raises(TypeError):
        field_run.plan(tmp_path / "c", ["package-mini"], [0], ["none"], perception="image", **kwargs)
    with pytest.raises(SystemExit):
        field_run.main(["plan", "--templates", "scout_follow", "--seeds", "1", "--arms", "none", "--perception", "image", "--out", str(tmp_path / "d")])
    capsys.readouterr()
    assert not (tmp_path / "c").exists() and not (tmp_path / "d").exists()


# --- the code, the subset and the paid run end to end -------------------------------------------------------------------

def paid_fake(tmp_path, monkeypatch) -> None:
    """A fake claude that reports the right org for `auth` and, as a session, writes an `end` row and answers once. It finds the
    run folder in the field server's args in the mcp.json it is handed (its cwd is a neutral folder)."""
    fake_claude(tmp_path, monkeypatch, f"""import json, pathlib, sys
if sys.argv[1:2] == ["auth"]:
    print(json.dumps({{"orgId": {ORG!r}}}))
    sys.exit(0)
config = json.loads(pathlib.Path(sys.argv[sys.argv.index("--mcp-config") + 1]).read_text(encoding="utf-8"))
run = pathlib.Path(config["mcpServers"]["field"]["args"][3])
sys.stdin.buffer.readline()
with (run / "steps.jsonl").open("a", encoding="utf-8") as stream:
    stream.write(json.dumps({{"step": 10, "status": "end"}}) + "\\n")
print(json.dumps({{"type": "result", "subtype": "success", "session_id": "s", "num_turns": 1, "total_cost_usd": 0.02, "usage": {{}}}}),
      flush=True)
""")


def test_a_paid_run_refuses_when_the_code_changed_since_the_plan_as_it_refuses_a_changed_arm(tmp_path, monkeypatch):
    """The plan names the checkout it measured; a run on other code (another rev, or another uncommitted diff) is refused
    before anything is built, with a new plan as the way out. The same code is let through."""
    paid_fake(tmp_path, monkeypatch)
    plan = write_plan(tmp_path / "out")
    kwargs = {"allow_paid": True, "budget_usd": 5.0, "expected_org": ORG}
    assert field_run.run_all(tmp_path / "out", **kwargs)["runs"] == []
    for changed in ({"rev": "0" * 40}, {"dirty_sha256": "ab" * 32}):
        (tmp_path / "out" / "plan.json").write_text(json.dumps({**plan, "code": {**plan["code"], **changed}}), encoding="utf-8")
        with pytest.raises(BenchError) as raised:
            field_run.run_all(tmp_path / "out", **kwargs)
        assert raised.value.code == "code_changed" and raised.value.allowed == ["a new plan"]


def test_a_subset_of_the_planned_runs_is_played_and_an_unknown_id_is_refused(tmp_path):
    """`ids` narrows what a run plays (here read from a dry run) to the named planned runs, and a name the plan does not have
    is refused with the real ones."""
    out = tmp_path / "out"
    field_run.plan(out, ["scout_follow"], [1, 2], ["none"], harness_name="claude-code", steps=10)
    both = field_run.run_all(out, dry_run=True)["runs"]
    one = field_run.run_all(out, dry_run=True, ids=["scout_follow-s2/none"])["runs"]
    assert [r["id"] for r in both] == ["scout_follow-s1/none", "scout_follow-s2/none"]
    assert [r["id"] for r in one] == ["scout_follow-s2/none"]
    with pytest.raises(BenchError) as raised:
        field_run.run_all(out, dry_run=True, ids=["scout_follow-s9/none"])
    assert raised.value.code == "unknown_run" and "scout_follow-s2/none" in raised.value.allowed


def test_a_run_carries_the_plans_loss_in_run_json_and_its_schedule_is_checked_against_the_session(tmp_path, monkeypatch):
    """The played run's run.json holds the plan's `loss` (the key the server reads the pause steps from) and `source`; the
    session's record is merged beside it, and a fake session that never paused is a `loss_mismatch` against [3]."""
    paid_fake(tmp_path, monkeypatch)
    out = tmp_path / "o"
    plan = field_run.plan(out, ["scout_follow"], [2], ["none"], harness_name="claude-code", steps=10, loss="forced",
                          loss_after=[3])
    [item] = plan["runs"]
    result = field_run._execute(out, plan, item, field_run.Budget(5.0), {**OPTS, "run_usd": 1.0, "arms": {"none": field_arms.load("none")}})
    assert result["status"] == "complete", result
    meta = json.loads((out / item["dir"] / "run.json").read_text(encoding="utf-8"))
    assert meta["loss"] == {"mode": "forced", "after": [3], "compact_tokens": 0} and meta["source"] == "sim"
    assert meta["neutral"] == field_driver.neutral_dir(out / item["dir"]).as_posix()      # where the session lived, named by no arm
    assert meta["loss_schedule"] == [3] and meta["loss_mismatch"]["compact_boundary"] == 0
    assert meta["usage"]["dollars"] == pytest.approx(0.02)
    assert (out / item["dir"] / "frames").is_dir() and not (field_driver.neutral_dir(out / item["dir"]) / "frames").exists()   # moved in


def test_twelve_workers_are_allowed_and_more_refused(tmp_path):
    """The benchmark runs 12 sessions at once; 13 is out of range."""
    write_plan(tmp_path, harness="scripted")
    assert field_run.run_all(tmp_path, workers=12) == {"dry_run": False, "spent_usd": None, "runs": []}
    with pytest.raises(BenchError) as raised:
        field_run.run_all(tmp_path, workers=13)
    assert raised.value.code == "invalid_config"


def test_the_budget_waits_for_running_launches_to_settle_and_refuses_only_when_nothing_is_running():
    """A launch reserves its ceiling ($1) while it runs; with $2.5 total and two running, a third waits instead of being skipped,
    and goes ahead once one settles at its real cost ($0.4). It is refused only when nothing runs and it still does not fit.
    Regression (calibration, 1 October): refusing at once skipped 7 of 36 runs with $10.6 of $18 spent."""
    import threading

    budget = field_run.Budget(2.5)
    assert budget.reserve(1.0) and budget.reserve(1.0)
    got = []
    waiter = threading.Thread(target=lambda: got.append(budget.reserve(1.0)))
    waiter.start()
    waiter.join(0.2)
    assert waiter.is_alive() and not got                       # waiting, not skipped
    budget.settle(1.0, 0.4)
    waiter.join(5)
    assert got == [True] and budget.spent == pytest.approx(2.4)
    budget.settle(1.0, 0.5)
    budget.settle(1.0, 0.5)
    assert budget.spent == pytest.approx(1.4) and budget.running == 0
    assert not budget.reserve(1.5)                             # nothing running: it can never fit


# --- arms by path, the ledger on failure, the code at each launch ---------------------------------------------------------

def arm_file(folder: Path, name: str, file: str = "v.toml") -> Path:
    """A copy of the `none` arm under another `name`, as a TOML file FILE (whose stem is not the name)."""
    import re
    folder.mkdir(exist_ok=True)
    text = re.sub(r'^name = ".*"', f'name = "{name}"', (field_arms.ARMS_DIR / "none.toml").read_text(encoding="utf-8"), count=1, flags=re.MULTILINE)
    (folder / file).write_text(text, encoding="utf-8")
    return folder / file


@pytest.mark.parametrize("absolute", [True, False])
def test_an_arm_given_as_a_path_runs_in_a_folder_named_by_its_name_inside_the_output(tmp_path, monkeypatch, absolute):
    """Regression (final review I2): the run folder came from the command-line string, so an absolute path raised WinError 123
    after writing run files into the working directory, and `arms/v.toml` nested the run at runs/<task>/arms/v.toml, where
    grade_all and the report (which read runs/*/*) never saw it. The folder is the arm's own `name` (v.toml says "variant-1")
    for either spelling, the plan keeps where to find the file, and nothing lands outside the output."""
    from loci_bench import field_scripted
    monkeypatch.setattr(field_scripted, "run", lambda *args, **kwargs: {})
    monkeypatch.chdir(tmp_path)
    file = arm_file(tmp_path / "arms", "variant-1")
    out = tmp_path / "out"
    value = field_run.plan(out, ["package-mini"], [0], ["none", str(file) if absolute else "arms/v.toml"], harness_name="scripted",
                           source="recorded", packages=FIXTURES)
    assert [r["id"] for r in value["runs"]] == ["package-mini-s0/none", "package-mini-s0/variant-1"]
    assert value["runs"][1]["dir"] == "runs/package-mini-s0/variant-1" and set(value["arms"]) == {"none", "variant-1"}
    assert value["arm_sources"] == {"none": "none", "variant-1": file.resolve().as_posix()}
    result = field_run.run_all(out, workers=1)
    assert [r["status"] for r in result["runs"]] == ["complete", "complete"], result
    assert sorted(p.name for p in out.glob("runs/*/*")) == ["none", "variant-1"]
    assert {p.name for p in tmp_path.iterdir()} == {"arms", "out", "temp"}                      # temp: the private neutral folders


def test_two_arms_with_one_name_and_a_name_that_cannot_name_a_folder_are_refused_at_plan_time(tmp_path):
    """A run folder is named by the arm's `name`, so two arms with one name would share it, and a name such as "../x" would leave
    the output: both are refused before anything is written, saying what is allowed."""
    twin = arm_file(tmp_path / "arms", "none", file="twin.toml")
    with pytest.raises(BenchError) as raised:
        field_run.plan(tmp_path / "a", ["scout_follow"], [1], ["none", str(twin)], harness_name="scripted")
    assert raised.value.code == "duplicate_arm"
    with pytest.raises(BenchError) as raised:
        field_run.plan(tmp_path / "a", ["scout_follow"], [1], [str(arm_file(tmp_path / "arms", "../escape"))], harness_name="scripted")
    assert raised.value.code == "invalid_arm" and raised.value.allowed
    assert not (tmp_path / "a").exists()


def test_a_scripted_run_that_fails_is_reported_with_its_error_and_recorded_failed(tmp_path, monkeypatch):
    """A scripted agent that cannot play an arm raises (here a refused brief): the run is `failed`, its error is in the returned
    row and in run.json, and the other runs still play. Nothing about it is hidden behind a score."""
    from loci_bench import field_scripted

    def play(*args, **kwargs):
        raise BenchError("scripted_brief_failed", "recall(brief=true) after a loss was refused", where="recall")
    monkeypatch.setattr(field_scripted, "run", play)
    out = tmp_path / "out"
    field_run.plan(out, ["package-mini"], [0], ["none"], harness_name="scripted", source="recorded", packages=FIXTURES)
    [row] = field_run.run_all(out, workers=1)["runs"]
    assert row["status"] == "failed" and "refused" in row["error"]
    meta = json.loads((out / "runs" / "package-mini-s0" / "none" / "run.json").read_text(encoding="utf-8"))
    assert meta["status"] == "failed" and meta["error"] == row["error"]


def test_a_reservation_is_settled_even_when_a_run_cannot_record_its_own_failure(tmp_path, monkeypatch):
    """Regression (final review I2): an exception that escaped `_execute` before `budget.settle` left `running` above zero for
    good, so every worker waiting in `reserve` hung. The ledger is settled in a `finally`: after the exception nothing is
    running, nothing is spent (the run never launched) and the whole budget can be reserved again."""
    plan = write_plan(tmp_path)
    item = {**ITEM, "template": "no_such_template", "id": "no_such_template-s1/loci", "dir": "runs/no_such_template-s1/loci"}

    def refuse(*args, **kwargs):
        raise OSError("the disk refused run.json")
    monkeypatch.setattr(field_run, "_merge", refuse)
    budget = field_run.Budget(1.0)
    with pytest.raises(OSError):
        field_run._execute(tmp_path, plan, item, budget, {**OPTS, "run_usd": 1.0, "arms": {"loci": ARM}})
    assert budget.running == 0 and budget.spent == 0.0
    assert budget.reserve(1.0)


def test_a_launch_whose_code_changed_is_not_started_and_frees_its_reservation(tmp_path):
    """Regression (final review I3): the code was checked once per `run_all`, so later waves ran whatever was in src/ when they
    launched. Each paid launch checks again: a changed code identity is status `code_changed`, no run folder, no money held."""
    plan = write_plan(tmp_path)
    plan["code"] = {**plan["code"], "dirty_sha256": "ab" * 32}
    budget = field_run.Budget(1.0)
    result = field_run._execute(tmp_path, plan, ITEM, budget, {**OPTS, "arms": {"loci": ARM}})
    assert result["status"] == "code_changed" and "new plan" in result["why"]
    assert budget.spent == 0.0 and budget.running == 0 and not (tmp_path / ITEM["dir"]).exists()


def test_code_that_changes_after_the_gates_stops_the_next_launch_and_costs_nothing(tmp_path, monkeypatch):
    """The gates pass at the start of `run_all` and the code then changes (a lane merged, a file was edited) before the launch:
    the run is reported `code_changed`, spent_usd is 0 and no session folder exists."""
    paid_fake(tmp_path, monkeypatch)
    out = tmp_path / "out"
    field_run.plan(out, ["scout_follow"], [2], ["none"], harness_name="claude-code", steps=10)
    first = field_run.code_identity()
    seen = []

    def drifting() -> dict:
        seen.append(1)
        return first if len(seen) == 1 else {**first, "dirty_sha256": "cd" * 32}
    monkeypatch.setattr(field_run, "code_identity", drifting)
    result = field_run.run_all(out, allow_paid=True, budget_usd=5.0, expected_org=ORG)
    assert [r["status"] for r in result["runs"]] == ["code_changed"] and result["spent_usd"] == 0.0
    assert not (out / "runs").exists()


# --- the account's usage limit ----------------------------------------------------------------------------------------------

def limit_fake(tmp_path, monkeypatch, message: str) -> Path:
    """A fake claude whose session ends at once in a result saying MESSAGE (subtype success, is_error true: Claude Code's
    usage-limit ending); it counts its launches in the returned file."""
    launches = tmp_path / "launches.txt"
    fake_claude(tmp_path, monkeypatch, f"""import json, sys
if sys.argv[1:2] == ["auth"]:
    print(json.dumps({{"orgId": {ORG!r}}}))
    sys.exit(0)
open({str(launches)!r}, "a").write("x")
sys.stdin.buffer.readline()
print(json.dumps({{"type": "result", "subtype": "success", "is_error": True, "result": {message!r}, "session_id": "s", "num_turns": 1,
                  "total_cost_usd": 0.0, "usage": {{}}}}), flush=True)
""")
    return launches


@pytest.mark.parametrize("message,limited", [("You've hit your session limit · resets 9pm", True),
                                             ("Claude AI USAGE LIMIT reached", True), ("rate limited, try again", False)])
def test_after_a_run_that_hit_the_usage_limit_nothing_more_is_launched_and_later_runs_are_skipped(tmp_path, monkeypatch, message, limited):
    """Regression (18 October): the session limit ended a run in a result whose error reads `success: You've hit your session limit`,
    and the runner kept launching: 23 Haiku runs died at step -1 in 9 s each. After the first run whose error says so (any case, or
    "usage limit") no run is launched: each later one is `skipped`, why "usage limit", with no folder and no money reserved. The run
    that hit it stays recorded as it ended; any other error does not stop the rest."""
    launches = limit_fake(tmp_path, monkeypatch, message)
    out = tmp_path / "out"
    plan = field_run.plan(out, ["scout_follow"], [1, 2, 3], ["none"], harness_name="claude-code", steps=10)
    arm = field_arms.load("none")
    monkeypatch.setattr(field_run, "_load_arm", lambda value, name: arm)
    result = field_run.run_all(out, allow_paid=True, budget_usd=5.0, expected_org=ORG, workers=1)
    first, *rest = result["runs"]
    assert first["status"] == "incomplete" and message[:20] in first["error"]
    if limited:
        assert rest == [{"id": item["id"], "status": "skipped", "why": "usage limit"} for item in plan["runs"][1:]]
        assert launches.read_text(encoding="utf-8") == "x" and not (out / plan["runs"][1]["dir"]).exists()
        assert result["spent_usd"] == pytest.approx(0.0)
    else:
        assert [r["status"] for r in rest] == ["incomplete", "incomplete"] and launches.read_text(encoding="utf-8") == "xxx"
    meta = json.loads((out / plan["runs"][0]["dir"] / "run.json").read_text(encoding="utf-8"))
    assert meta["status"] == "incomplete" and meta["error"] == first["error"]


@pytest.mark.parametrize("status, code", [("failed", 1), ("prepare_failed", 1), ("code_changed", 1), ("incomplete", 0), ("complete", 0), ("skipped", 0)])
def test_the_run_command_exits_nonzero_only_when_a_run_could_not_be_played(tmp_path, monkeypatch, status, code):
    """A script reads the exit code: a run that failed or could not even be prepared is the tool's failure. `incomplete` (the agent did not
    finish) and `skipped` are outcomes the report shows."""
    monkeypatch.setattr(field_run, "run_all", lambda *args, **kwargs: {"dry_run": False, "runs": [{"id": "x", "status": status}]})
    assert field_run.main(["run", "--out", str(tmp_path)]) == code
