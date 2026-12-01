"""The docs keep to the code: the README holds the install lines the contract holds, docs/reference.md is the
generated reference, docs/agents.md names every recall form and every error code, and the commands the docs show name modules and
files that exist."""
from __future__ import annotations

import re
import shlex
from pathlib import Path

from loci import claims, contract, reference

ROOT = Path(__file__).resolve().parents[1]
FORMS = ("id", "brief", "route", "self", "changes_since", "stale", "coverage", "near", "what", "in")
MOVED = "loci." + "eval"                                   # the package that became benchmarks/loci_bench
LIVE_DOCS = (
    "README.md",
    "DESIGN.md",
    "docs/agents.md",
    "docs/reference.md",
    "examples/apartment/README.md",
    "e2e/README.md",
    "benchmarks/README.md",
    "benchmarks/analysis/README.md",
    "benchmarks/field/README.md",
    "benchmarks/stbench/README.md",
    "benchmarks/vsi/README.md",
)


def text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_the_readme_holds_both_install_lines_of_the_contract():
    readme = text("README.md")
    assert set(contract.INSTALL) == {"claude", "codex"}
    for host, line in contract.INSTALL.items():
        assert line in readme, f"README.md lacks the {host} install line"


def test_the_readme_says_how_to_warm_the_first_start_with_the_same_spec_as_the_install_line():
    """The first start builds loci from git, and Codex gives a server 10 s by default: warm the cache once, or raise the timeout."""
    spec = shlex.split(contract.INSTALL["claude"])[7]
    readme = " ".join(text("README.md").split())
    assert f'uvx --from "{spec}" loci describe' in readme and "startup_timeout_sec" in readme and "10 s" in readme
    assert spec in contract.INSTALL["codex"]


def test_the_agents_guide_says_a_recall_with_an_unknown_or_invalid_key_is_invalid_recall():
    guide = " ".join(text("docs/agents.md").split())
    assert "unknown key" in guide and "`invalid_recall` too" in guide and "never answers `unknown_field` or `invalid_field`" in guide


def test_the_reference_is_what_loci_describe_prints():
    assert text("docs/reference.md").rstrip("\n") == reference.markdown().rstrip("\n"), "regenerate: loci describe --markdown > docs/reference.md"


def test_the_agents_guide_names_every_recall_form():
    guide = text("docs/agents.md")
    assert set(contract.RECALL["properties"]) >= set(FORMS)
    for form in FORMS:
        assert f"`{form}" in guide, f"docs/agents.md does not name the recall form {form}"


def test_the_agents_guide_names_every_error_code():
    guide = text("docs/agents.md")
    missing = [code for code in contract.ERRORS if f"`{code}`" not in guide]
    assert not missing, f"docs/agents.md does not name {missing}"


def test_the_agents_guide_names_every_tool_and_the_dynamics():
    guide = text("docs/agents.md")
    for name in contract.TOOLS:
        assert f"**{name}**" in guide or f"## {name}" in guide, name
    for dynamics in claims.DYNAMICS:
        assert f"`{dynamics}`" in guide, dynamics


def test_the_commands_in_the_docs_name_modules_that_exist():
    """`python -m loci_bench.X` in a live doc: X is a module of the bench; a stale command would fail here, not for a user."""
    bench = ROOT / "benchmarks" / "loci_bench"
    for doc in LIVE_DOCS:
        for module in re.findall(r"python -m loci_bench\.(\w+)", text(doc)):
            assert (bench / f"{module}.py").is_file(), f"{doc} runs loci_bench.{module}, which does not exist"
        assert MOVED not in text(doc), f"{doc} names {MOVED}, which moved to loci_bench"


def test_the_links_of_the_live_docs_point_at_files_that_exist():
    for doc in LIVE_DOCS:
        folder = (ROOT / doc).parent
        for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", text(doc)):
            if re.match(r"[a-z]+:", target):
                continue
            assert (folder / target).exists(), f"{doc} links to {target}, which does not exist"
