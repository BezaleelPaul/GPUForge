"""Build and execute safe, process-local game launch plans."""

from __future__ import annotations

import os
import shlex
import subprocess
from dataclasses import asdict, dataclass, field

from gpuforge.capabilities.context import Context
from gpuforge.capabilities.registry import Capability, env_for
from gpuforge.rendering.resolution import Resolution, ResolutionError, resolve

# Gamescope arguments that are safe on Mesa/Intel
_GAMESCOPE_BASE = ("-f",)


@dataclass
class LaunchPlan:
    argv: list[str]
    env: dict[str, str] = field(default_factory=dict)
    render: dict[str, int] | None = None
    display: dict[str, int] | None = None
    wrappers: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def command_line(self) -> str:
        return shlex.join(self.argv)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["command_line"] = self.command_line
        return data


def _display_resolution(ctx: Context) -> Resolution | None:
    display = ctx.report.display
    if display.width and display.height:
        return Resolution(display.width, display.height)
    return None


def _gamescope_platform_args(ctx: Context) -> list[str]:
    """Gamescope backend flags that work on this session type.

    Under GNOME/KDE Wayland, nested Gamescope needs the Wayland backend and
    ``--expose-wayland`` so Vulkan WSI can create swapchains.  On X11 the
    default backend is left alone.
    """
    if "wayland" in (ctx.system.session_type or "").lower():
        return ["--backend", "wayland", "--expose-wayland"]
    return []


def build_plan(
    ctx: Context,
    profile: dict,
    user_argv: list[str],
    caps: list[Capability],
    render: str | None = None,
    use_gamemode: bool | None = None,
    use_mangohud: bool | None = None,
    use_gamescope: bool | None = None,
    include_experimental: bool = False,
) -> LaunchPlan:
    if not user_argv:
        raise ValueError("no game command supplied (use -- <command>)")

    display = _display_resolution(ctx)
    custom = render or profile.get("render") or profile.get("resolution")
    try:
        render_res = resolve(profile.get("preset"), display, custom)
    except ResolutionError as exc:
        raise ResolutionError(str(exc)) from exc

    want_game = profile.get("gamemode", True) if use_gamemode is None else use_gamemode
    want_hud = profile.get("mangohud", True) if use_mangohud is None else use_mangohud
    want_scope = profile.get("gamescope", False) if use_gamescope is None else use_gamescope

    notes: list[str] = []
    env = env_for(profile, caps, include_experimental=include_experimental)
    argv = list(user_argv)

    if want_hud:
        if ctx.has_tool("mangohud"):
            argv = ["mangohud"] + argv
            notes.append("MangoHud wraps the game (innermost); disable with --no-hud for clean runs.")
        else:
            notes.append("MangoHud requested but not installed; continuing without it.")

    if want_scope:
        if ctx.has_tool("gamescope") and display:
            fsr_enabled = bool(profile.get("fsr", False))
            scope = ["gamescope"] + _gamescope_platform_args(ctx)
            scope += [
                "-W",
                str(display.width),
                "-H",
                str(display.height),
                "-w",
                str(render_res.width),
                "-h",
                str(render_res.height),
            ]
            scope += list(_GAMESCOPE_BASE)
            if fsr_enabled:
                scope += ["-F", "fsr"]
                strength = profile.get("fsr_strength")
                if isinstance(strength, int) and 0 <= strength <= 20:
                    scope += ["--fsr-sharpness", str(strength)]
            scope += ["--"]
            argv = scope + argv
            notes.append(
                f"Gamescope renders at {render_res} and upscales to {display}"
                + (" using FSR." if fsr_enabled else " using linear scaling.")
            )
        else:
            notes.append(
                "Gamescope requested but not installed (or display unknown); running without it."
            )

    if want_game:
        if ctx.has_tool("gamemoderun"):
            argv = ["gamemoderun"] + argv
            notes.append("GameMode wraps the whole chain.")
        else:
            notes.append("GameMode requested but gamemoderun is not installed.")

    wrappers = [token for token in ("gamemoderun", "gamescope", "mangohud") if token in argv]
    return LaunchPlan(
        argv=argv,
        env=env,
        render=render_res.to_dict(),
        display={"width": display.width, "height": display.height} if display else None,
        wrappers=wrappers,
        notes=notes,
    )


def execute(plan: LaunchPlan, dry_run: bool = False) -> int:
    if dry_run:
        return 0
    merged = dict(os.environ)
    merged.update(plan.env)
    try:
        proc = subprocess.run(plan.argv, env=merged, check=False)
        return proc.returncode
    except FileNotFoundError as exc:
        raise RuntimeError(f"cannot launch {plan.argv[0]!r}: {exc}") from exc
