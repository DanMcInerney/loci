"""Layers (BUILD-PLAN §8.1). A module imports, at module level, only modules of its own layer or an earlier one; the record
layer imports only earlier record modules; the beliefs layer has no import cycle. The record layer, and every other
top-level module, uses only the standard library at module level: `mcp` and `anyio` are imported inside `server` functions.

    record      errors, stamps, ids, ledger, evidence, claims        (in that order)
    contract    contract, validation
    beliefs     identities, placement, persistence, history, space, derive, replies, questions, and any top-level
                module named in no other layer (open: a lane may add one to stay under 500 lines)
    write       canonical, annotate, capture, observation, withdraw, place, memory
    interface   hooks, server, reference, cli, explore, __init__

The 500-line limit also covers the benchmark package, `benchmarks/loci_bench`; the boundary between the two is `benchmarks/tests/test_boundary.py`."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "loci"
BENCH = ROOT / "benchmarks" / "loci_bench"
RECORD = ["errors", "stamps", "ids", "ledger", "evidence", "claims"]
CONTRACT = ["contract", "validation"]
BELIEFS = ["identities", "placement", "persistence", "history", "space", "derive", "replies", "questions"]
WRITE = ["canonical", "annotate", "capture", "observation", "withdraw", "place", "memory"]
INTERFACE = ["hooks", "server", "reference", "cli", "explore", "__init__"]
STDLIB = set(sys.stdlib_module_names) | {"loci", "__future__"}


def top_level() -> list[Path]:
    """The package's own top-level modules."""
    return sorted(PACKAGE.glob("*.py"))


def layer_of(stem: str) -> int:
    """0 record, 1 contract, 2 beliefs (every module named in no other layer), 3 write, 4 interface."""
    for index, names in enumerate((RECORD, CONTRACT, [], WRITE, INTERFACE)):
        if stem in names:
            return index
    return 2


def third_party(module: Path) -> list[str]:
    """The top-level packages a module imports at module level (not under a function, a class or `if TYPE_CHECKING`)."""
    names = []
    for node in ast.parse(module.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            names.append(node.module or "")
    return [name.split(".")[0] for name in names]


def loci_imports(module: Path) -> set[str]:
    """The loci modules a module imports at module level (`from . import x`, `from .x import y`, `from loci.x import y`)."""
    found = set()
    for node in ast.parse(module.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.ImportFrom) and (node.level == 1 or (node.module or "").split(".")[0] == "loci"):
            base = (node.module or "").removeprefix("loci").lstrip(".")
            found |= {base.split(".")[0]} if base else {alias.name for alias in node.names}
        elif isinstance(node, ast.Import):
            found |= {alias.name.split(".")[1] for alias in node.names if alias.name.startswith("loci.")}
    return found


def test_every_module_sits_in_one_layer_in_order():
    """Imports go down the layers: record, contract, beliefs, write, interface."""
    for module in top_level():
        layer = layer_of(module.stem)
        for name in loci_imports(module):
            other = layer_of(name)
            assert other <= layer, f"{module.name} (layer {layer}) imports {name} (layer {other}) at module level"


def test_the_record_layer_imports_only_earlier_record_modules():
    for index, name in enumerate(RECORD):
        module = PACKAGE / f"{name}.py"
        if not module.exists():
            continue
        wrong = loci_imports(module) - set(RECORD[:index])
        assert not wrong, f"{name}.py imports {sorted(wrong)} at module level, which is not earlier in the record layer"


def test_the_beliefs_layer_has_no_import_cycle():
    graph = {path.stem: {name for name in loci_imports(path) if layer_of(name) == 2} for path in top_level()
             if layer_of(path.stem) == 2}
    state: dict[str, int] = {}                                                # 1: on the current path, 2: finished

    def visit(name: str, path: list[str]) -> None:
        assert state.get(name) != 1, "import cycle: " + " -> ".join([*path[path.index(name):], name])
        if state.get(name) == 2:
            return
        state[name] = 1
        for other in sorted(graph.get(name, ())):
            visit(other, [*path, name])
        state[name] = 2

    for name in sorted(graph):
        visit(name, [])


def test_the_record_layer_imports_only_the_standard_library():
    for name in RECORD:
        module = PACKAGE / f"{name}.py"
        if module.exists():
            for imported in third_party(module):
                assert imported in STDLIB, f"{module.name} imports {imported}"


def test_every_top_level_module_imports_only_the_standard_library_at_module_level():
    for module in top_level():
        for imported in third_party(module):
            assert imported in STDLIB, f"{module.name} imports {imported} at module level"


def test_the_server_imports_mcp_and_anyio_only_inside_functions():
    server = PACKAGE / "server.py"
    if server.exists():
        assert not {"mcp", "anyio"} & set(third_party(server)), "server.py imports mcp or anyio at module level"


def test_modules_stay_under_500_lines():
    """Every module of the package, and of the benchmark package beside it."""
    for root in (PACKAGE, BENCH):
        for module in root.rglob("*.py"):
            lines = len(module.read_text(encoding="utf-8").splitlines())
            assert lines < 500, f"{module.relative_to(ROOT)} has {lines} lines"


def test_the_explorer_page_files_stay_under_500_lines():
    """The HTML, CSS and JavaScript we maintain are served as written. vendor/ holds upstream Three.js."""
    explorer = PACKAGE / "explorer"
    for page in explorer.rglob("*"):
        if not page.is_file() or page.is_relative_to(explorer / "vendor"):
            continue
        lines = len(page.read_text(encoding="utf-8").splitlines())
        assert lines < 500, f"{page.relative_to(ROOT)} has {lines} lines"


def test_design_md_names_every_module_with_the_one_concept_it_owns():
    """DESIGN.md §3's table is where a reader, or the next feature, finds the owner of a concept: every module has a row there."""
    import re
    rows = [line for line in (ROOT / "DESIGN.md").read_text(encoding="utf-8").splitlines() if line.startswith("| ")]
    named = {name for row in rows for name in re.findall(r"`(\w+)`", row.split("|")[2])}
    missing = [module.stem for module in top_level() if module.stem not in named]
    assert not missing, f"DESIGN.md's module table names no row for {missing}"
