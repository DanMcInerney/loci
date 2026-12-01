"""Smoke-test an installed core or MCP distribution from outside the checkout."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from contextlib import chdir
from importlib import metadata, resources
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory


def core(executable: Path) -> None:
    assert find_spec("mcp") is None
    assert find_spec("loci_bench") is None
    package = metadata.distribution("loci")
    assert package.metadata.get_all("Provides-Extra") == ["mcp"]
    assert package.metadata["License-Expression"] == "MIT"
    assert package.metadata.get_all("License-File")
    page = resources.files("loci").joinpath("explorer")
    html = page.joinpath("index.html").read_text(encoding="utf-8")
    imports = json.loads(re.search(r'<script type="importmap">(.*?)</script>', html, re.DOTALL)[1])["imports"]
    for module in imports.values():
        assert module.startswith("/") and not module.startswith("//") and page.joinpath(module[1:]).is_file(), module
    version = subprocess.check_output([executable, "--version"], text=True)
    assert version.strip() == f"loci {package.version}"
    entry = {"seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2}}]}
    subprocess.run([executable, "remember", "home"], input=json.dumps(entry), text=True, check=True)
    reply = subprocess.check_output([executable, "recall", "home", '{"what":"mug"}'])
    assert b"mug-" in reply
    server = subprocess.run([executable, "serve", "home"], capture_output=True, timeout=10, check=False)
    assert server.returncode == 2 and json.loads(server.stderr)["error"] == "missing_extra"


def mcp(executable: Path) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "e2e"))
    from loci_stdio import connect, run

    async def play():
        async with connect([str(executable), "serve", "home"]) as session:
            assert {tool["name"] for tool in session.tools} == {"remember", "recall", "view", "forget"}
            recorded = await session.call("remember", {"seen": [{"id": "new", "kind": "mug", "at": {"x": 1, "y": 2}}], "detail": True})
            assert recorded.error is None
            recalled = await session.call("recall", {"what": "mug"})
            assert recalled.error is None and recorded.data["handles"][0] in recalled.text

    run(play())


if __name__ == "__main__":
    binary = Path(sys.executable).with_name("loci.exe" if sys.platform == "win32" else "loci")
    with TemporaryDirectory() as temp, chdir(temp):
        {"core": core, "mcp": mcp}[sys.argv[1]](binary)
