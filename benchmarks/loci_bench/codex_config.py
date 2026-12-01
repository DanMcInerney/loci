"""Explicit Codex CLI configuration for reproducible evaluations; no auth files are copied."""
from __future__ import annotations

from pathlib import Path

DISABLED_FEATURES = (
    "apps", "plugins", "remote_plugin", "browser_use", "browser_use_external", "computer_use",
    "image_generation", "multi_agent", "multi_agent_v2", "hooks", "memories", "workspace_dependencies",
    "skill_search", "skill_mcp_dependency_install", "goals", "tool_suggest", "sleep_tool", "shell_snapshot",
)


def codex_options(work: Path, servers, effort: str, env: dict[str, str], file_tools: bool) -> dict:
    """CLI overrides outrank inherited configuration; explicit MCP works with approvals disabled."""
    options = {
        "approval_policy": "never",
        "sandbox_mode": "workspace-write" if file_tools else "read-only",
        "web_search": "disabled",
        "project_doc_max_bytes": 0,
        "history.persistence": "none",
        "features.shell_tool": file_tools,
        "features.unified_exec": file_tools,
        "features.view_image": file_tools,
        **{f"features.{name}": False for name in DISABLED_FEATURES},
        "mcp_servers": {s.name: {"command": s.command, "args": list(s.args), "env": s.env,
                                 "required": True, "default_tools_approval_mode": "approve"} for s in servers},
        "skills.config": _disabled_skills(work, env),
    }
    if effort != "default":
        options["model_reasoning_effort"] = effort
    return options


def _disabled_skills(work: Path, env: dict[str, str]) -> list[dict]:
    """Disable discovered user/project skills and bundled skills that may be installed at startup."""
    user = Path(env.get("USERPROFILE") or env.get("HOME") or Path.home())
    codex = Path(env.get("CODEX_HOME") or user / ".codex")
    roots = {codex / "skills", user / ".agents" / "skills"}
    roots.update(parent / ".agents" / "skills" for parent in (work, *work.parents))
    # The probed Codex CLI matches the SKILL.md file, not its directory.
    paths = {codex / "skills" / ".system" / name / "SKILL.md"
             for name in ("imagegen", "openai-docs", "plugin-creator", "skill-creator", "skill-installer")}
    for root in roots:
        if root.is_dir():
            paths.update(root.rglob("SKILL.md"))
    return [{"path": str(path), "enabled": False} for path in sorted(paths)]
