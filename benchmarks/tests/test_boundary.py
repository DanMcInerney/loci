"""The boundary between loci and its benchmarks (BUILD-PLAN §4): a benchmark talks to loci only through `loci serve`, so no module of
`loci_bench` imports `loci`, and loci, the product, never imports `loci_bench`. Checked by AST, at any depth: a lazy import inside a
function counts too, and so does `importlib.import_module("loci...")`."""
from __future__ import annotations

import ast
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "benchmarks" / "loci_bench"
LOCI = ROOT / "src" / "loci"


def imported(module: Path) -> set[str]:
    """Every absolute module name the file imports, in any scope (relative imports are inside the package and are skipped)."""
    names = set()
    for node in ast.walk(ast.parse(module.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module)
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "import_module"
              and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
            names.add(node.args[0].value)
    return names


def is_package(name: str, package: str) -> bool:
    return name == package or name.startswith(package + ".")


def test_there_are_modules_on_both_sides_of_the_boundary():
    assert len(list(BENCH.glob("*.py"))) > 30 and len(list(LOCI.glob("*.py"))) > 15


def test_no_module_of_loci_bench_imports_loci():
    found = {module.name: sorted(name for name in imported(module) if is_package(name, "loci")) for module in sorted(BENCH.rglob("*.py"))}
    assert not {name: imports for name, imports in found.items() if imports}, "loci_bench talks to loci only through `loci serve`"


def test_no_module_of_loci_imports_loci_bench():
    found = {module.name: sorted(name for name in imported(module) if is_package(name, "loci_bench")) for module in sorted(LOCI.rglob("*.py"))}
    assert not {name: imports for name, imports in found.items() if imports}, "the product does not know its benchmarks"


def test_loci_bench_does_not_declare_loci_as_a_dependency():
    """It runs the `loci` installed beside it (the workspace environment, or a user's), whatever version that is."""
    project = tomllib.loads((ROOT / "benchmarks" / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    declared = [*project["dependencies"], *(d for extra in project.get("optional-dependencies", {}).values() for d in extra)]
    assert not [d for d in declared if d.replace("-", "_").lower().startswith("loci") and not d.lower().startswith("loci-bench")], declared


def test_the_checker_sees_a_lazy_import_and_an_import_module_call(tmp_path):
    """The two ways around a module-level check are both caught."""
    sample = tmp_path / "sample.py"
    sample.write_text("import importlib\n\ndef f():\n    from loci.errors import LociError\n    return importlib.import_module('loci.cli'), LociError\n",
                      encoding="utf-8")
    assert {name for name in imported(sample) if is_package(name, "loci")} == {"loci.errors", "loci.cli"}
