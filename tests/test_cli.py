"""The command line: every command, `describe --core [--files]`, the generated reference, errors on stderr with exit code 2,
and `serve` making a missing place."""
from __future__ import annotations

import importlib
import io
import json
import sqlite3
import sys
from pathlib import Path

import pytest

import loci
from loci import cli, contract, hooks, reference

E2E = Path(__file__).resolve().parents[1] / "e2e"
DOCS = Path(__file__).resolve().parents[1] / "docs" / "reference.md"
OBSERVATION = {"time": "2026-12-14T09:40:05Z", "seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2}}], "note": "a mug"}


def run(capsys, *argv: str, stdin: str | None = None, monkeypatch=None) -> tuple[int, str, str]:
    if stdin is not None:
        monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
    code = cli.main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


def runs(place: Path) -> list[tuple]:
    connection = sqlite3.connect(f"{(place / 'ledger.sqlite').as_uri()}?mode=ro", uri=True)
    try:
        return connection.execute("SELECT producer, model, json_extract(params, '$.tool') FROM runs ORDER BY started_at").fetchall()
    finally:
        connection.close()


def test_create_makes_a_place_and_refuses_an_existing_one(tmp_path, capsys):
    code, out, err = run(capsys, "create", str(tmp_path / "home"))
    assert (code, err) == (0, "") and out.startswith("Made a place at ") and (tmp_path / "home" / "place.json").is_file()
    code, out, err = run(capsys, "create", str(tmp_path / "home"))
    assert (code, out) == (2, "") and json.loads(err)["error"] == "already_a_place"


def test_remember_reads_a_file_or_stdin_and_prints_the_text_or_the_data(tmp_path, capsys, monkeypatch):
    place = str(tmp_path / "home")
    path = tmp_path / "observation.json"
    path.write_text(json.dumps(OBSERVATION), encoding="utf-8-sig")
    code, out, err = run(capsys, "remember", place, str(path))
    assert (code, err) == (0, "") and out.startswith("r-") and "mug-" in out
    code, out, _ = run(capsys, "remember", place, "-", "--json", stdin=json.dumps(OBSERVATION), monkeypatch=monkeypatch)
    data = json.loads(out)
    assert code == 0 and data["time"] == "2026-12-14T09:40:05Z" and len(data["handles"]) == 1
    code, out, _ = run(capsys, "remember", place, stdin=json.dumps({"note": "by default from stdin"}), monkeypatch=monkeypatch)
    assert code == 0 and out.startswith("r-")


def test_check_passes_an_intact_place_and_exits_1_naming_a_damaged_file(tmp_path, files, capsys, monkeypatch):
    place = tmp_path / "home"
    run(capsys, "remember", str(place), "--files", str(files), stdin=json.dumps({"files": ["k1.jpg"]}), monkeypatch=monkeypatch)
    code, out, err = run(capsys, "check", str(place))
    assert (code, err) == (0, "") and out.strip() == "Checked 1 file(s): 1 intact, 0 damaged, 0 missing."
    next((place / "evidence").rglob("*.jpg")).write_bytes(b"not the frame")
    code, out, _ = run(capsys, "check", str(place), "--json")
    data = json.loads(out)
    assert code == 1 and data["intact"] == 0 and [item["name"] for item in data["damaged"]] == ["k1.jpg"]
    code, out, _ = run(capsys, "check", str(place))
    assert code == 1 and out.splitlines()[1].startswith("damaged: k1.jpg (e-")


def test_check_refuses_what_is_no_place_and_makes_nothing(tmp_path, capsys):
    code, out, err = run(capsys, "check", str(tmp_path / "nowhere"))
    assert (code, out) == (2, "") and json.loads(err)["error"] == "not_a_place" and not (tmp_path / "nowhere").exists()


def test_remember_makes_a_missing_place_but_recall_does_not(tmp_path, capsys, monkeypatch):
    code, _, _ = run(capsys, "remember", str(tmp_path / "new"), stdin=json.dumps({"note": "x"}), monkeypatch=monkeypatch)
    assert code == 0 and (tmp_path / "new" / "place.json").is_file()
    code, out, err = run(capsys, "recall", str(tmp_path / "nowhere"))
    assert (code, out) == (2, "") and json.loads(err)["error"] == "not_a_place" and not (tmp_path / "nowhere").exists()


def test_remember_errors_print_as_json_on_stderr_with_exit_2(tmp_path, capsys, monkeypatch):
    place = str(tmp_path / "home")
    code, out, err = run(capsys, "remember", place, stdin="not json", monkeypatch=monkeypatch)
    assert (code, out) == (2, "") and json.loads(err)["error"] == "invalid_field"
    code, out, err = run(capsys, "remember", place, stdin="{}", monkeypatch=monkeypatch)
    assert (code, out) == (2, "") and set(json.loads(err)) == {"error", "message", "where", "allowed"}
    assert json.loads(err)["error"] == "empty_observation"
    code, _, err = run(capsys, "remember", place, str(tmp_path / "missing.json"))
    assert code == 2 and json.loads(err)["error"] == "not_found"


def test_recall_takes_inline_json_stdin_or_nothing(tmp_path, capsys, monkeypatch):
    place = str(tmp_path / "home")
    run(capsys, "remember", place, stdin=json.dumps(OBSERVATION), monkeypatch=monkeypatch)
    for argv, stdin in ((["recall", place], None), (["recall", place, '{"what": "mug"}'], None), (["recall", place, "-"], '{"brief": true}')):
        code, out, err = run(capsys, *argv, "--json", stdin=stdin, monkeypatch=monkeypatch)
        assert (code, err) == (0, "") and "form" in json.loads(out), argv
    code, out, err = run(capsys, "recall", place, '{"limit": 0}')
    assert code == 2 and json.loads(err)["error"] == "invalid_recall"
    code, out, err = run(capsys, "recall", place, "{")
    assert code == 2 and json.loads(err)["error"] == "invalid_field"


def test_forget_takes_one_target_and_a_reason(tmp_path, capsys, monkeypatch):
    place = str(tmp_path / "home")
    _, out, _ = run(capsys, "remember", place, "--json", stdin=json.dumps(OBSERVATION), monkeypatch=monkeypatch)
    observation = json.loads(out)["observation"]
    code, out, err = run(capsys, "forget", place, "--observation", observation, "--reason", "a shadow")
    assert (code, err) == (0, "") and out.startswith("Forgot 4 claims (observation r-")
    new = out.split("(observation ")[1].split(")")[0]
    code, out, _ = run(capsys, "forget", place, "--observation", new, "--reason", "no, real", "--json")
    assert code == 0 and json.loads(out)["forgot"] == 4
    for argv, error in ((["--reason", "x"], "one_target"), (["--observation", observation, "--id", "x", "--reason", "x"], "one_target"),
                        (["--observation", observation], "missing_field"), (["--claim", "c-none", "--reason", "x"], "unknown_claim")):
        code, out, err = run(capsys, "forget", place, *argv)
        assert (code, out) == (2, "") and json.loads(err)["error"] == error, argv


def test_remember_keeps_the_files_of_a_look_inside_the_files_folder_and_attach_is_gone(tmp_path, files, capsys, monkeypatch):
    place = str(tmp_path / "home")
    loci.create(place).close()
    call = lambda *names: json.dumps({"files": list(names)})
    code, out, err = run(capsys, "remember", place, "--files", str(files), "--json", stdin=call("k1.jpg", "copy.jpg"), monkeypatch=monkeypatch)
    data = json.loads(out)
    assert (code, err) == (0, "") and [file["name"] for file in data["files"]] == ["k1.jpg", "copy.jpg"]
    assert data["files"][0]["evidence"] == data["files"][1]["evidence"], "the same bytes are one evidence, under two names"
    code, out, err = run(capsys, "remember", place, "--files", str(files), stdin=call("k2.jpg"), monkeypatch=monkeypatch)
    assert code == 0 and out.startswith("k2.jpg.") and str(files) not in out
    code, _, err = run(capsys, "remember", place, stdin=call("k1.jpg"), monkeypatch=monkeypatch)
    assert code == 2 and json.loads(err)["error"] == "no_files_folder"
    code, _, err = run(capsys, "remember", place, "--files", str(files), stdin=call("../outside"), monkeypatch=monkeypatch)
    assert code == 2 and json.loads(err)["error"] == "outside_files"
    with pytest.raises(SystemExit):
        cli.main(["attach", place, "k1.jpg", "--files", str(files)])
    capsys.readouterr()


def test_the_producer_and_model_go_before_or_after_the_command(tmp_path, capsys, monkeypatch):
    place = tmp_path / "home"
    note = json.dumps({"note": "x"})
    run(capsys, "remember", str(place), stdin=note, monkeypatch=monkeypatch)
    run(capsys, "--producer", "person", "--model", "m1", "remember", str(place), stdin=note, monkeypatch=monkeypatch)
    run(capsys, "remember", str(place), "--producer", "tool", "--model", "m2", stdin=note, monkeypatch=monkeypatch)
    assert runs(place) == [("agent", None, "remember"), ("person", "m1", "remember"), ("tool", "m2", "remember")]


def test_describe_prints_the_core_a_server_serves_and_lists_the_four_tools_one_line_each(capsys):
    code, out, _ = run(capsys, "describe", "--core")
    assert code == 0 and out.strip() == contract.core() and "attach" not in out
    code, out, _ = run(capsys, "describe")
    listed = [line.split(":", 1)[0].strip() for line in out.split("\n\n")[0].splitlines()[1:]]
    assert code == 0 and listed == list(contract.TOOLS) and contract.core() in out
    assert all(len(line) < 140 for line in out.split("\n\n")[0].splitlines())


def test_describe_recorded_prints_the_recorded_roles_core_and_tools_and_the_default_stays_the_default(capsys):
    code, out, _ = run(capsys, "describe", "--core", "--recorded")
    assert code == 0 and out.strip() == contract.core(recorded=True) != contract.core()
    code, out, _ = run(capsys, "describe", "--recorded")
    listed = [line.split(":", 1)[0].strip() for line in out.split("\n\n")[0].splitlines()[1:]]
    assert code == 0 and listed == list(contract.TOOLS) and contract.core(recorded=True) in out and contract.core() not in out
    assert run(capsys, "describe")[1] == reference.overview() + "\n", "without --recorded: the default role"


def test_describe_hooks_prints_the_settings_for_the_server_the_host_names(capsys):
    code, out, _ = run(capsys, "describe", "--hooks")
    assert code == 0 and json.loads(out) == hooks.settings()
    assert json.loads(run(capsys, "describe", "--hooks", "my-loci")[1]) == hooks.settings("my-loci")


def test_describe_markdown_is_the_generated_reference_and_docs_reference_md_is_that(capsys):
    code, out, _ = run(capsys, "describe", "--markdown")
    assert code == 0 and out == reference.markdown() + "\n" and "\r" not in out
    for name in contract.TOOLS:
        assert f"### {name}" in out
    for code_ in contract.ERRORS:
        assert f"`{code_}`" in out
    assert DOCS.read_text(encoding="utf-8").replace("\r\n", "\n") == out


def test_the_reference_documents_both_roles_the_recorded_core_and_what_the_recorded_remember_lacks(capsys):
    """An agent's host and a person read docs/reference.md: the recorded role's core and four lean texts must be there beside the
    default's, with the recording fields `remember` lacks and the `look` it requires named."""
    out = run(capsys, "describe", "--markdown")[1]
    default, recorded = out.split("## The recorded role", 1)
    recorded = recorded.split("## Claims", 1)[0]
    assert contract.core() in default and contract.core(recorded=True) in recorded and contract.core(recorded=True) not in default
    assert "loci serve PLACE --recorded" in recorded
    for name in ("remember", "recall", "view", "forget"):
        assert f"### {name} (recorded)" in recorded and contract.TOOLS_RECORDED[name]["description"] in recorded, name
    assert "has no `files`, `sensor`, `time`, `setup`, `mounts` or `pose`, and requires `look`" in recorded


def test_the_old_commands_are_gone(capsys):
    for old in ("add", "claim", "observe", "retract", "query", "changes", "process", "produce", "feed", "pipe", "world", "export"):
        with pytest.raises(SystemExit) as exit_:
            cli.main([old, "place"])
        assert exit_.value.code == 2, old
        capsys.readouterr()
    with pytest.raises(SystemExit):
        cli.main(["serve", "place", "--tools", "recall"])


def test_serve_makes_a_missing_place_and_takes_files_and_model(tmp_path, files):
    if str(E2E) not in sys.path:
        sys.path.insert(0, str(E2E))
    loci_stdio = importlib.import_module("loci_stdio")
    place = tmp_path / "not" / "yet"

    async def play():
        async with loci_stdio.connect(loci_stdio.serve_argv(place, files=files, model="claude-x")) as session:
            await session.call("remember", {"note": "from a served place"})
            return [tool["name"] for tool in session.tools]

    assert loci_stdio.run(play()) == list(contract.TOOLS)
    assert runs(place) == [("agent", "claude-x", "remember")]


def test_serve_recorded_is_the_agents_server_of_a_loop_that_records_and_serve_without_it_is_not(tmp_path):
    """`--recorded` reaches the server a host starts: its core and tools are the recorded role's, its `remember` refuses a recording
    field, and it makes the missing place."""
    if str(E2E) not in sys.path:
        sys.path.insert(0, str(E2E))
    loci_stdio = importlib.import_module("loci_stdio")
    place = tmp_path / "recorded" / "place"

    async def play(argv):
        async with loci_stdio.connect(argv) as session:
            return session.instructions, {tool["name"]: tool["description"] for tool in session.tools}, await session.call("remember", {"look": "k0", "time": 1})

    instructions, tools, refused = loci_stdio.run(play(loci_stdio.serve_argv(place) + ["--recorded", "--model", "m"]))
    assert instructions == contract.core(recorded=True)
    assert tools == {tool["name"]: tool["description"] for tool in contract.tools(recorded=True)}
    assert refused.error["error"] == "unknown_field" and refused.error["where"] == "time" and "loop records" in refused.error["message"]
    assert (place / "place.json").is_file()
    instructions, tools, _ = loci_stdio.run(play(loci_stdio.serve_argv(place)))
    assert instructions == contract.core() and tools["remember"] == contract.TOOLS["remember"]["description"]
