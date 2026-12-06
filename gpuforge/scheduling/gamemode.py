"""GameMode detection and process wrapping."""

from __future__ import annotations

from gpuforge.core.schema import ToolInfo
from gpuforge.core.util import run, which


def detect() -> ToolInfo:
    path = which("gamemoderun") or which("/usr/games/gamemoderun")
    version = None
    if path:
        result = run([path, "--version"], timeout=5)
        version = result.first_line or None
    return ToolInfo(name="gamemoderun", available=bool(path), path=path, version=version)


def prefix() -> list[str]:
    tool = detect()
    return [tool.path] if tool.available and tool.path else []


def wrap(argv: list[str]) -> list[str]:
    if not argv:
        raise ValueError("no command supplied")
    prefix_argv = prefix()
    return prefix_argv + list(argv) if prefix_argv else list(argv)


def status() -> str:
    tool = detect()
    if tool.available:
        return f"GameMode available at {tool.path}" + (f" ({tool.version})" if tool.version else "")
    return "GameMode not installed (apt install gamemode)"
