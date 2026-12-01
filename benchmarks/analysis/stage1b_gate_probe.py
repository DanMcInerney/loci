"""Stage 1b's free gate, part 1: the fixed footprint of each variant in real tokens. One minimal `codex exec` on sol per configuration (no MCP
server; stage 1's real `loci serve`; the real `tape` server; the B, B-nopose and C stubs), and the first request's input tokens from its Codex
session log. The difference from the no-server call is the server's footprint (its tool definitions and instructions)."""
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PY = Path(sys.executable).as_posix()
HERE = Path(__file__).resolve().parent
SESS = Path.home() / ".codex" / "sessions"
PROMPT = "Reply with the single word OK. Do not call any tool."
# SpatiotemporalBench's own Codex setup (stbench/codex_exec.py at c1df626): tools in the prompt directly, Codex's helpers off
DISABLED = ("shell_tool", "unified_exec", "browser_use", "browser_use_external", "browser_use_full_cdp_access",
            "computer_use", "image_generation", "apps", "plugins", "multi_agent", "multi_agent_v2", "view_image",
            "skill_search", "tool_suggest", "goals", "hooks", "workspace_dependencies", "remote_plugin", "sleep_tool")
CONFIG = ("sandbox_mode=read-only", "approval_policy=never", "web_search=disabled",
          "skills.include_instructions=false", "include_environment_context=false",
          "include_permissions_instructions=false", "include_collaboration_mode_instructions=false",
          "include_apps_instructions=false")
CATALOG_PATCH = {"apply_patch_tool_type": None, "experimental_supported_tools": [], "multi_agent_version": None,
                 "tool_mode": "direct", "supports_search_tool": False}
MODEL = "gpt-6.1-sol"


def catalog(tmp: Path) -> Path:
    """The installed Codex's model catalog with the benchmark's patch on the probed model."""
    models = json.loads(subprocess.run([shutil.which("codex"), "debug", "models"], capture_output=True, text=True, encoding="utf-8",
                                       stdin=subprocess.DEVNULL, timeout=120, check=False).stdout)["models"]
    for m in models:
        if m.get("slug") == MODEL:
            m.update(CATALOG_PATCH)
    path = tmp / "models.json"
    path.write_text(json.dumps({"models": models}), encoding="utf-8")
    (tmp / "instructions.md").write_text("You are a helpful assistant. Use the tools you are given when they help.", encoding="utf-8")
    return path


def servers(tmp: Path) -> dict[str, list[str] | None]:
    gate = str(HERE / "stage1b_gate_server.py").replace("\\", "/")
    place = lambda n: str(tmp / n).replace("\\", "/")
    (tmp / "frames").mkdir()
    return {"none": None,
            "stage1": [PY, "-m", "loci.cli", "serve", place("p1")],
            "tape": [PY, "-m", "loci_bench.tape", "serve", place("p2"), "--frames", place("frames")],
            "B": [PY, gate, "B"], "Bnopose": [PY, gate, "Bnopose"], "B2": [PY, gate, "B2"], "C": [PY, gate, "C"],
            "recorded": [PY, gate, "recorded"]}                              # the shipped role: contract.tools(recorded=True) and core


def settings(command: list[str] | None) -> list[str]:
    if command is None:
        return []
    name = "loci"
    return ["-c", f"mcp_servers.{name}.command={json.dumps(command[0], ensure_ascii=False)}",
            "-c", f"mcp_servers.{name}.args={json.dumps(command[1:], ensure_ascii=False)}",
            "-c", f"mcp_servers.{name}.required=true", "-c", f"mcp_servers.{name}.startup_timeout_sec=60"]


def first_input(since: float) -> tuple[int | None, str | None]:
    newest = max((p for p in SESS.glob("*/*/*/*.jsonl") if p.stat().st_mtime >= since), key=lambda p: p.stat().st_mtime, default=None)
    if newest is None:
        return None, None
    for line in newest.open(encoding="utf-8"):
        if '"type":"token_usage_record"' in line[:400]:
            return ((json.loads(line).get("payload") or {}).get("usage") or {}).get("input_tokens"), newest.name
    return None, newest.name


def main() -> None:
    chosen = sys.argv[1:] or ["none", "stage1", "tape", "B", "Bnopose", "C", "none"]
    with tempfile.TemporaryDirectory() as tmp:
        table = servers(Path(tmp))
        models = catalog(Path(tmp))
        out = {}
        for name in chosen:
            start = time.time() - 1
            base = ["-c", f"model_catalog_json={json.dumps(models.as_posix(), ensure_ascii=False)}",
                    "-c", f"model_instructions_file={json.dumps((Path(tmp) / 'instructions.md').as_posix(), ensure_ascii=False)}"]
            for c in CONFIG:
                base += ["-c", c]
            for feature in DISABLED:
                base += ["--disable", feature]
            argv = [shutil.which("codex") or "codex", "exec", "--skip-git-repo-check", "--ignore-user-config", "-m", MODEL,
                    "-c", "model_reasoning_effort='low'", *base, *settings(table[name]), PROMPT]
            run = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240, cwd=tmp,
                                 stdin=subprocess.DEVNULL, check=False)
            tokens, session = first_input(start)
            out.setdefault(name, []).append(tokens)
            print(f"{name:8s} first request input {tokens}  (exit {run.returncode}; {session}; reply {run.stdout.strip()[-40:]!r})", flush=True)
        base = [t for t in out.get("none", []) if t]
        if base:
            print("footprint over none:", {n: v[0] - base[0] for n, v in out.items() if v and v[0] and n != "none"})


if __name__ == "__main__":
    main()
