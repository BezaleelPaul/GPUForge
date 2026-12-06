"""GPUForge command-line interface.

The CLI is intentionally dependency-free (Python standard library only) and
never performs privileged or permanent changes unless the user explicitly
passes ``--apply`` / ``--yes``.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from gpuforge import __version__
from gpuforge.benchmarking.compare import compare_files, format_comparison
from gpuforge.benchmarking.runner import run_benchmark
from gpuforge.capabilities.context import Context
from gpuforge.capabilities.registry import (
    build as build_capabilities,
)
from gpuforge.capabilities.registry import (
    env_for,
    recommended_profile,
)
from gpuforge.capabilities.registry import (
    summary as capability_summary,
)
from gpuforge.compatibility.matrix import format_matrix
from gpuforge.core import paths
from gpuforge.core.util import (
    human_bytes,
    human_mb,
    is_root,
    load_json,
    split_env_assignments,
    write_json,
)
from gpuforge.framegen.lsfg import detect_lsfg, frame_generation_env
from gpuforge.hardware.detect import detect_all
from gpuforge.memory.meminfo import format_readings as format_memory
from gpuforge.memory.meminfo import read as read_memory
from gpuforge.monitor.monitor import run as monitor_run
from gpuforge.profiles.manager import (
    all_profiles,
    create_profile,
    find,
    installed_games,
    resolve_launch,
    save_user_profile,
    user_profile,
)
from gpuforge.rendering.launch import build_plan, execute
from gpuforge.rendering.resolution import Resolution, ResolutionError, parse_resolution
from gpuforge.safety.journal import RestoreError, record
from gpuforge.safety.journal import restore as restore_config
from gpuforge.shaders.cache import CacheError, format_inspection, inspect
from gpuforge.shaders.cache import clear as clear_cache
from gpuforge.telemetry.report import build_report, format_report, write_report
from gpuforge.upscaling.fsr import explain as explain_fsr
from gpuforge.upscaling.fsr import plan as fsr_plan

_COLORS = {"green": "32", "yellow": "33", "red": "31", "cyan": "36", "bold": "1"}
_TOOL_PACKAGES = {
    "vulkaninfo": "vulkan-tools",
    "glxinfo": "mesa-utils",
    "mangohud": "mangohud",
    "gamemoderun": "gamemode",
    "gamescope": "gamescope",
    "sensors": "lm-sensors",
    "steam": "steam-installer",
    "intel_gpu_top": "intel-gpu-tools",
}


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------


def _color(text: str, color: str) -> str:
    if not sys.stdout.isatty() or os.environ.get("NO_COLOR"):
        return text
    return f"\033[{_COLORS.get(color, '0')}m{text}\033[0m"


def _json(data: object) -> None:
    print(json.dumps(data, indent=2, default=str))


def _table(headers: list[str], rows: list[list[object]]) -> str:
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(str(cell)))
    lines = ["  ".join(str(h).ljust(widths[i]) for i, h in enumerate(headers))]
    lines.append("  ".join("-" * width for width in widths))
    for row in rows:
        lines.append("  ".join(str(cell).ljust(widths[i]) for i, cell in enumerate(row)))
    return "\n".join(lines)


def _load_context(fast: bool = False) -> Context:
    return Context(detect_all(include_slow=not fast))


def _display(ctx: Context) -> Resolution | None:
    display = ctx.report.display
    if display.width and display.height:
        return Resolution(display.width, display.height)
    return None


def _strip_command(values: list[str] | None) -> list[str]:
    values = list(values or [])
    if values and values[0] == "--":
        values = values[1:]
    return values


def _override_profile(profile: dict, args: argparse.Namespace) -> dict:
    result = dict(profile)
    if getattr(args, "preset", None):
        result["preset"] = args.preset
    if getattr(args, "render", None):
        result["render"] = args.render
    for attribute, key in (
        ("fsr", "fsr"),
        ("gamemode", "gamemode"),
        ("hud", "mangohud"),
        ("gamescope", "gamescope"),
    ):
        value = getattr(args, attribute, None)
        if value is not None:
            result[key] = value
    if getattr(args, "env", None):
        env = dict(result.get("env", {}))
        env.update(split_env_assignments(args.env))
        result["env"] = env
    return result


def _profile_for(args: argparse.Namespace, recommendation: dict) -> dict:
    if getattr(args, "game", None):
        game = find(args.game)
        if not game:
            raise ValueError(f"unknown game profile: {args.game!r} (try `gpuforge profiles`)")
        saved = user_profile(game.get("id", ""))
        profile = dict(saved) if saved else create_profile(game, recommendation)
    else:
        saved_default = load_json(paths.profile_path(), default=None)
        profile = dict(saved_default) if isinstance(saved_default, dict) else dict(recommendation)
    return _override_profile(profile, args)


def _format_hardware(report) -> str:
    system = report.system
    lines: list[str] = []
    lines.append(f"System : {system.distro} | kernel {system.kernel} | "
                 f"{system.desktop or 'desktop?'} ({system.session_type or 'session?'})")
    lines.append(
        f"CPU    : {system.cpu_model} "
        f"({system.physical_cores}c/{system.logical_cores}t)"
    )
    lines.append(
        f"RAM    : {human_mb(system.ram_total_mb)} total, "
        f"{human_mb(system.ram_available_mb)} available, "
        f"swap {human_mb(system.swap_total_mb)}"
    )
    for gpu in report.gpus:
        lines.append(
            f"GPU    : {gpu.name} [{gpu.pci_id}] vendor={gpu.vendor} "
            f"driver={gpu.driver or '?'}"
        )
        vram = (
            f"{human_mb(gpu.vram_mb)} (shared system RAM)"
            if gpu.vram_mb and gpu.shared_memory
            else human_mb(gpu.vram_mb)
            if gpu.vram_mb
            else "unknown"
        )
        lines.append(
            f"         integrated={gpu.integrated} vram={vram} "
            f"render_node={gpu.render_node or 'n/a'}"
        )
        if gpu.frequency:
            current = gpu.frequency.get("act") or gpu.frequency.get("cur")
            lines.append(
                f"         GPU freq: {current if current is not None else '?'} MHz now, "
                f"{gpu.frequency.get('min', '?')}-{gpu.frequency.get('max', '?')} MHz "
                f"(boost {gpu.frequency.get('boost', '?')})"
            )
        if gpu.opengl:
            lines.append(
                f"         OpenGL: {gpu.opengl.get('version')} "
                f"({gpu.opengl.get('renderer')})"
            )
        if gpu.vulkan:
            lines.append(
                f"         Vulkan: {gpu.vulkan.get('api_version')} "
                f"({gpu.vulkan.get('driver_name')})"
            )
    display = report.display
    lines.append(
        f"Display: {display.width}x{display.height} @ "
        f"{display.refresh_hz or '?'} Hz, compositor={display.compositor or '?'}"
    )
    lines.append("Tools  :")
    for name, tool in sorted(report.tools.items()):
        mark = "yes" if tool.available else "no"
        lines.append(f"  {mark:>3}  {name:<18} {tool.version or tool.path or ''}")
    if report.caches:
        lines.append("Caches :")
        for cache in report.caches:
            size = human_bytes(cache.size_bytes) if cache.exists else "missing"
            lines.append(f"  {cache.name:<24} {size:>10}  {cache.path}")
    if report.thermal.warnings:
        lines.append("Warnings:")
        lines.extend(f"  - {warning}" for warning in report.thermal.warnings)
    return "\n".join(lines)


def _print_profile(profile: dict, ctx: Context, experimental: bool = False) -> None:
    display = _display(ctx)
    lines = [
        f"Target GPU : {ctx.gpu.name if ctx.gpu else 'unknown'}",
        f"Profile    : {profile.get('name') or 'system default'}"
        + (f" ({profile.get('id')})" if profile.get("id") else ""),
        f"Preset     : {profile.get('preset')}",
        f"Render     : {profile.get('render') or profile.get('resolution')}",
        f"FSR        : {profile.get('fsr')} (strength {profile.get('fsr_strength')})",
        f"GameMode   : {profile.get('gamemode')}",
        f"MangoHud   : {profile.get('mangohud')}",
        f"Gamescope  : {profile.get('gamescope')}",
    ]
    render_value = profile.get("render") or profile.get("resolution") or "native"
    if display and render_value != "native":
        try:
            plan_value = fsr_plan(parse_resolution(str(render_value)), display)
            lines.append(f"Upscaling  : {explain_fsr(plan_value)}")
        except (ResolutionError, ValueError):
            lines.append("Upscaling  : render resolution cannot be parsed")
    elif display:
        lines.append(f"Upscaling  : native {display}")
    optimisations = profile.get("optimisations", [])
    if optimisations:
        lines.append(f"Enabled    : {', '.join(optimisations)}")
    env = profile.get("env", {})
    if experimental:
        env = env_for(profile, build_capabilities(ctx), include_experimental=True)
    if env:
        lines.append("")
        lines.append("Environment (process-local):")
        lines.extend(f"  export {key}={value}" for key, value in sorted(env.items()))
    for note in profile.get("notes", []):
        lines.append(f"note: {note}")
    print("\n".join(lines))


def _print_metrics(result) -> None:
    metrics = result.metrics
    def number(key: str, suffix: str = "") -> str:
        value = metrics.get(key)
        return f"{value:.2f}{suffix}" if isinstance(value, (int, float)) else "n/a"

    print(f"Benchmark : {result.label}")
    print(f"Source    : {result.source}")
    print("Real game-rendered FPS only; generated frames are never counted.")
    print(
        _table(
            ["metric", "value"],
            [
                ["samples", metrics.get("samples", 0)],
                ["average FPS", number("avg_fps")],
                ["minimum FPS", number("min_fps")],
                ["1% low FPS", number("one_percent_low_fps")],
                ["0.1% low FPS", number("point_one_percent_low_fps")],
                ["average frame time", number("avg_frametime_ms", " ms")],
                ["p99 frame time", number("p99_frametime_ms", " ms")],
                ["frame-time consistency", number("frametime_consistency")],
                ["GPU load", number("gpu_load_avg", " %")],
                ["CPU load", number("cpu_load_avg", " %")],
                ["CPU temp", number("cpu_temp_avg", " C")],
            ],
        )
    )
    for note in result.notes:
        print(f"note: {note}")


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def cmd_doctor(args: argparse.Namespace) -> int:
    ctx = _load_context(fast=args.fast)
    caps = build_capabilities(ctx)
    checks: list[dict[str, str]] = []

    def check(name: str, status: str, detail: str, fix: str = "") -> None:
        checks.append({"name": name, "status": status, "detail": detail, "fix": fix})

    py = sys.version_info
    check(
        "python",
        "pass" if py >= (3, 10) else "fail",
        f"{py.major}.{py.minor}.{py.micro}",
        "Install Python 3.10 or newer." if py < (3, 10) else "",
    )
    check("os", "pass", f"{ctx.system.distro} / {ctx.system.kernel}")
    gpu = ctx.gpu
    if gpu:
        check("gpu", "pass", f"{gpu.name} [{gpu.pci_id}] vendor={gpu.vendor}")
    else:
        check("gpu", "fail", "no display controller detected", "Check `lspci` and the GPU driver.")
    if gpu and gpu.driver:
        check("driver", "pass", gpu.driver)
    else:
        check("driver", "warn", "no kernel driver reported", "Verify the GPU driver is loaded.")
    if ctx.has_opengl():
        check("opengl", "pass", str(gpu.opengl.get("version")))
    else:
        check("opengl", "warn", "no OpenGL renderer", "Install mesa-utils / the GPU driver.")
    if ctx.has_vulkan():
        check("vulkan", "pass", f"{gpu.vulkan.get('api_version')} ({gpu.vulkan.get('driver_name')})")
    else:
        check("vulkan", "warn", "no Vulkan device", "Install mesa-vulkan-drivers / vulkan-tools.")
    check(
        "mesa",
        "pass" if ctx.is_mesa() else "warn",
        "Mesa driver detected" if ctx.is_mesa() else "Mesa not detected",
    )
    display = ctx.report.display
    check(
        "display",
        "pass" if display.width else "warn",
        f"{display.width}x{display.height} @ {display.refresh_hz or '?'} Hz"
        if display.width
        else "display resolution unknown",
    )
    for tool in ("mangohud", "gamemoderun", "sensors"):
        available = ctx.has_tool(tool)
        package = _TOOL_PACKAGES.get(tool, tool)
        check(
            tool,
            "pass" if available else "warn",
            "installed" if available else "not installed",
            "" if available else f"sudo apt install {package}",
        )
    for tool, package in (("gamescope", "gamescope"), ("steam", "steam-installer")):
        available = ctx.has_tool(tool)
        check(
            tool,
            "pass" if available else "warn",
            "installed" if available else "not installed (optional)",
            "" if available else f"sudo apt install {package}",
        )
    memory = read_memory()
    used = memory.get("ram_used_percent") or 0
    check(
        "memory",
        "pass" if used < 90 else "warn",
        f"{memory.get('ram_available_mb')} MiB available ({used}% used), "
        f"zram devices={len(memory.get('zram', []))}",
        "" if used < 90 else "Close heavy background apps before gaming.",
    )
    thermal = ctx.report.thermal
    check(
        "thermal",
        "pass" if not thermal.warnings else "warn",
        f"CPU {thermal.cpu_temp_c if thermal.cpu_temp_c is not None else '?'} C, "
        f"AC={'yes' if thermal.ac_online else 'no'}",
        "; ".join(thermal.warnings),
    )
    check(
        "permissions",
        "pass",
        "no root required; optimisations are process-local",
    )
    try:
        paths.ensure_dirs()
        probe = paths.cache_dir() / ".write-test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        check("config", "pass", str(paths.config_dir()))
    except OSError as exc:
        check("config", "fail", str(exc), "Make your XDG config/cache directories writable.")
    lsfg = detect_lsfg()
    check(
        "framegen",
        "pass" if lsfg.available else "warn",
        "LSFG-VK detected" if lsfg.available else "LSFG-VK not installed (optional)",
        "" if lsfg.available else "Frame generation stays disabled; this is not a failure.",
    )

    counts = {
        status: sum(1 for item in checks if item["status"] == status)
        for status in ("pass", "warn", "fail")
    }
    payload = {"checks": checks, "summary": counts, "capabilities": capability_summary(caps)}
    if args.json:
        _json(payload)
    else:
        print("GPUForge doctor")
        print("=" * 72)
        icons = {"pass": _color("PASS", "green"), "warn": _color("WARN", "yellow"), "fail": _color("FAIL", "red")}
        for item in checks:
            print(f"{icons[item['status']]:<12} {item['name']:<12} {item['detail']}")
            if item["fix"] and item["status"] != "pass":
                print(f"             fix: {item['fix']}")
        print()
        print(
            f"Summary: {counts['pass']} pass, {counts['warn']} warn, {counts['fail']} fail  |  "
            f"capabilities {payload['capabilities']['supported']}/{payload['capabilities']['total']} supported"
        )
    return 1 if counts["fail"] else 0


def cmd_hardware(args: argparse.Namespace) -> int:
    ctx = _load_context(fast=args.fast)
    if args.json:
        _json(ctx.report.to_dict())
    else:
        print(_format_hardware(ctx.report))
    return 0


def cmd_capabilities(args: argparse.Namespace) -> int:
    ctx = _load_context(fast=args.fast)
    caps = build_capabilities(ctx)
    if args.supported_only:
        caps = [cap for cap in caps if cap.supported]
    if args.json:
        _json({"summary": capability_summary(caps), "items": [cap.to_dict() for cap in caps]})
        return 0
    rows: list[list[object]] = []
    for cap in caps:
        rows.append(
            [
                "YES" if cap.supported else "no",
                cap.spec.id,
                cap.spec.vendor,
                cap.spec.risk,
                cap.reason if not cap.supported else cap.spec.name,
            ]
        )
    print(_table(["ok", "id", "vendor", "risk", "detail"], rows))
    print()
    print(f"Summary: {capability_summary(caps)}")
    return 0


def cmd_optimise(args: argparse.Namespace) -> int:
    ctx = _load_context(fast=False)
    caps = build_capabilities(ctx)
    recommendation = recommended_profile(ctx, caps)
    profile = _profile_for(args, recommendation)
    profile["env"] = env_for(profile, caps, include_experimental=args.experimental)
    if args.write:
        paths.ensure_dirs()
        target = paths.profile_path()
        write_json(target, profile)
        if args.game:
            save_user_profile(profile)
        record("optimise", {"game": args.game, "written": str(target), "profile": profile.get("id")})
        if not args.json:
            print(f"Wrote {target}")
    if args.json:
        _json(profile)
        return 0
    print("GPUForge optimisation")
    print("=" * 60)
    _print_profile(profile, ctx, experimental=args.experimental)
    print()
    print("Next: `gpuforge launch --game '<name>'` or `gpuforge launch -- <command>`")
    return 0


def cmd_profiles(args: argparse.Namespace) -> int:
    if args.installed:
        games = installed_games()
        if args.json:
            _json(games)
        else:
            if not games:
                print("No Steam games found in the detected libraries.")
                print("Libraries are read from ~/.steam/steam/steamapps/libraryfolders.vdf.")
            else:
                for appid, game in sorted(games.items(), key=lambda item: item[1]["name"].lower()):
                    print(f"{appid:>8}  {game['name']}")
        return 0
    if args.show:
        game = find(args.show)
        if not game:
            raise ValueError(f"unknown game profile: {args.show!r}")
        if args.json:
            _json(game)
        else:
            for key, value in game.items():
                print(f"{key:<22}: {value}")
        return 0
    if args.create:
        ctx = _load_context(fast=False)
        caps = build_capabilities(ctx)
        recommendation = recommended_profile(ctx, caps)
        game = find(args.create)
        if not game:
            raise ValueError(f"unknown game profile: {args.create!r}")
        profile = create_profile(game, recommendation)
        target = save_user_profile(profile)
        record("profile.create", {"game": game.get("id"), "path": str(target)})
        if args.json:
            _json(profile)
        else:
            print(f"Created/updated profile for {profile.get('name')} in {target}")
        return 0

    profiles = all_profiles()
    if args.json:
        _json(profiles)
        return 0
    rows = [
        [
            game.get("id", ""),
            game.get("name", ""),
            game.get("api", ""),
            game.get("preset", ""),
            "yes" if game.get("verified") else "no",
        ]
        for game in profiles
    ]
    print(_table(["id", "name", "api", "preset", "verified"], rows))
    print()
    print("Profiles are starting points, not verified per-game settings.")
    return 0


def cmd_benchmark(args: argparse.Namespace) -> int:
    ctx = _load_context(fast=False)
    caps = build_capabilities(ctx)
    profile = None
    if args.game:
        recommendation = recommended_profile(ctx, caps)
        profile = _profile_for(args, recommendation)
        argv = resolve_launch(profile)
        if not argv:
            raise ValueError(
                f"cannot find a launch command for {args.game!r}; install it or pass a command after --"
            )
        label = args.label or str(profile.get("name") or args.game)
    else:
        argv = _strip_command(args.command)
        label = args.label or (Path(argv[0]).name if argv else "")
    if not argv:
        raise ValueError("no command supplied; use `gpuforge benchmark --duration 30 -- <command>`")

    env_extra = split_env_assignments(args.env) if args.env else {}
    if args.optimise:
        if profile is None:
            profile = dict(recommended_profile(ctx, caps))
        env_extra.update(env_for(profile, caps, include_experimental=args.experimental))

    result = run_benchmark(
        argv,
        duration=args.duration,
        output_dir=args.output,
        label=label,
        env_extra=env_extra,
        wrapper=args.wrapper,
    )
    record(
        "benchmark",
        {
            "label": label,
            "ok": result.ok,
            "output_dir": result.output_dir,
            "avg_fps": result.result.metrics.get("avg_fps") if result.result else None,
        },
    )
    if args.json:
        _json(result.to_dict())
    else:
        if result.ok and result.result:
            _print_metrics(result.result)
            print()
            print(f"JSON   : {result.result_file}")
            print(f"MangoHud log: {result.log_file}")
        else:
            print(f"Benchmark failed: {result.reason}", file=sys.stderr)
            print(f"Output directory: {result.output_dir}", file=sys.stderr)
    return 0 if result.ok else 2


def cmd_compare(args: argparse.Namespace) -> int:
    comparison = compare_files(args.before, args.after)
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")
    if args.json:
        _json(comparison)
    else:
        print(format_comparison(comparison))
        if args.output:
            print(f"\nSaved: {args.output}")
    return 0


def cmd_launch(args: argparse.Namespace) -> int:
    ctx = _load_context(fast=False)
    caps = build_capabilities(ctx)
    recommendation = recommended_profile(ctx, caps)
    profile = _profile_for(args, recommendation)
    if args.game:
        argv = resolve_launch(profile)
        if not argv:
            raise ValueError(
                f"cannot find a launch command for {args.game!r}; install it or pass a command after --"
            )
    else:
        argv = _strip_command(args.command)
    if not argv:
        raise ValueError("no command supplied; use `gpuforge launch -- <command>`")

    plan = build_plan(
        ctx,
        profile,
        argv,
        caps,
        render=args.render,
        use_gamemode=args.gamemode,
        use_mangohud=args.hud,
        use_gamescope=args.gamescope,
        include_experimental=args.experimental,
    )
    if args.json:
        _json(plan.to_dict())
    else:
        print("Launch plan")
        print("=" * 60)
        print(f"Command : {plan.command_line}")
        if plan.render:
            print(f"Render  : {plan.render['width']}x{plan.render['height']}")
        if plan.display:
            print(f"Display : {plan.display['width']}x{plan.display['height']}")
        if plan.env:
            print("Environment:")
            for key, value in sorted(plan.env.items()):
                print(f"  export {key}={value}")
        for note in plan.notes:
            print(f"note: {note}")
        if args.dry_run:
            print("\nDry run: not executing.")
    record("launch", {"game": args.game, "command": plan.argv, "dry_run": args.dry_run})
    if args.dry_run:
        return 0
    return execute(plan)


def cmd_framegen(args: argparse.Namespace) -> int:
    status = detect_lsfg()
    if args.action == "status":
        if args.json:
            _json(status.to_dict())
        else:
            print("Frame generation status")
            print("=" * 60)
            print(f"Available : {'yes' if status.available else 'no'}")
            print(f"Reason    : {status.reason}")
            if status.executable:
                print(f"Executable: {status.executable}")
            if status.version:
                print(f"Version   : {status.version}")
            if status.layer_names:
                print(f"Layers    : {', '.join(status.layer_names)}")
            if status.config_paths:
                print(f"Config    : {', '.join(status.config_paths)}")
            print()
            print("Generated frames are NOT game-rendered FPS and add latency.")
        return 0

    # test
    if not status.available:
        print(f"Frame generation unavailable: {status.reason}", file=sys.stderr)
        return 2
    argv = _strip_command(args.command)
    if not argv:
        print(
            "LSFG-VK is installed, but a command is required to test it:\n"
            "  gpuforge framegen test --duration 30 -- <game-command>",
            file=sys.stderr,
        )
        return 2
    env = frame_generation_env(status)
    if not env:
        print(
            "LSFG-VK was detected but no Vulkan layer name could be identified; "
            "not enabling it blindly.",
            file=sys.stderr,
        )
        return 2
    baseline = run_benchmark(argv, duration=args.duration, label="framegen-off", output_dir=args.output)
    if not baseline.ok or not baseline.result:
        print(f"Baseline benchmark failed: {baseline.reason}", file=sys.stderr)
        return 2
    augmented = run_benchmark(
        argv,
        duration=args.duration,
        label="framegen-on",
        output_dir=args.output,
        env_extra=env,
    )
    if not augmented.ok or not augmented.result:
        print(f"Frame-generation benchmark failed: {augmented.reason}", file=sys.stderr)
        return 2
    comparison = {
        "before_label": "framegen-off",
        "after_label": "framegen-on",
        "metrics": [],
        "note": (
            "The 'after' run may show a higher displayed rate from interpolated frames. "
            "Only the underlying game-rendered rate is comparable."
        ),
    }
    from gpuforge.benchmarking.compare import compare

    comparison = compare(baseline.result.to_dict(), augmented.result.to_dict())
    comparison["note"] = (
        "Generated frames are not real game FPS. The 'after' average may include "
        "interpolated frames and is not a like-for-like throughput gain."
    )
    if args.json:
        _json(comparison)
    else:
        print(format_comparison(comparison))
        print(comparison["note"])
    return 0


def cmd_monitor(args: argparse.Namespace) -> int:
    return monitor_run(interval=args.interval, duration=args.duration, as_json=args.json)


def cmd_cache(args: argparse.Namespace) -> int:
    if args.action == "inspect":
        caches = inspect()
        if args.json:
            _json([cache.to_dict() for cache in caches])
        else:
            print(format_inspection(caches))
        return 0
    removed = clear_cache(args.which, confirm=args.yes)
    record("cache.clear", {"which": args.which, "removed": len(removed)})
    if args.json:
        _json({"which": args.which, "removed": removed})
    else:
        print(f"Removed {len(removed)} cache entries from {args.which}.")
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    result = restore_config(confirm=args.yes)
    if args.json:
        _json(result)
    else:
        if result["removed"]:
            for path in result["removed"]:
                print(f"removed {path}")
        else:
            print("Nothing to remove.")
        print(result["note"])
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    ctx = _load_context(fast=False)
    caps = build_capabilities(ctx)
    report = build_report(ctx, caps)
    if args.output:
        target = write_report(report, args.output, fmt=args.format)
        if not args.json:
            print(f"Report written to {target}")
    if args.json:
        _json(report)
    else:
        print(format_report(report))
    return 0


def cmd_matrix(args: argparse.Namespace) -> int:
    print(format_matrix())
    return 0


def cmd_memory(args: argparse.Namespace) -> int:
    data = read_memory()
    if args.json:
        _json(data)
    else:
        print(format_memory(data))
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    ctx = _load_context(fast=True)
    missing_tools = sorted(
        tool for tool in _TOOL_PACKAGES if not ctx.has_tool(tool)
    )
    packages = sorted({_TOOL_PACKAGES[tool] for tool in missing_tools})
    command = ["apt-get", "install", "-y", *packages] if packages else []
    payload = {
        "missing_tools": missing_tools,
        "packages": packages,
        "command": ("sudo " + " ".join(command)) if command else "",
        "applied": False,
    }
    if packages and args.apply:
        if not (is_root() or shutil.which("sudo")):
            raise RuntimeError("--apply needs root or sudo")
        prefix = [] if is_root() else ["sudo"]
        result = subprocess.run(prefix + command, check=False)
        payload["applied"] = result.returncode == 0
        record("install", {"packages": packages, "returncode": result.returncode})
    paths.ensure_dirs()
    if args.json:
        _json(payload)
    else:
        if not packages:
            print("All optional GPUForge tools are already installed.")
        else:
            print("Missing optional tools:", ", ".join(missing_tools))
            print("Install with:")
            print(f"  {payload['command']}")
            if not args.apply:
                print("(Re-run with --apply to execute it.)")
    return 0


def cmd_dashboard(args: argparse.Namespace) -> int:
    ctx = _load_context(fast=args.fast)
    caps = build_capabilities(ctx)
    recommendation = recommended_profile(ctx, caps)
    memory = read_memory()
    thermal = ctx.report.thermal
    lsfg = detect_lsfg()
    gpu = ctx.gpu
    payload = {
        "gpu": gpu.to_dict() if gpu else None,
        "system": ctx.system.to_dict(),
        "display": ctx.report.display.to_dict(),
        "capabilities": capability_summary(caps),
        "recommended": recommendation,
        "thermal": thermal.to_dict(),
        "memory": memory,
        "framegen": lsfg.to_dict(),
    }
    if args.json:
        _json(payload)
        return 0
    print("GPUForge dashboard")
    print("=" * 68)
    print(f"GPU      : {gpu.name if gpu else 'not detected'}")
    print(f"CPU      : {ctx.system.cpu_model} "
          f"({ctx.system.physical_cores}c/{ctx.system.logical_cores}t)")
    print(f"RAM      : {human_mb(ctx.system.ram_available_mb)} free / "
          f"{human_mb(ctx.system.ram_total_mb)} total")
    print(f"Display  : {ctx.report.display.width}x{ctx.report.display.height} @ "
          f"{ctx.report.display.refresh_hz or '?'} Hz")
    print(f"Driver   : {gpu.driver if gpu else '?'} | "
          f"OpenGL {gpu.opengl.get('version') if gpu else '?'} | "
          f"Vulkan {gpu.vulkan.get('api_version') if gpu else '?'}")
    if gpu and gpu.frequency:
        freq = gpu.frequency
        current = freq.get("act") or freq.get("cur")
        print(f"GPU MHz  : {current if current is not None else '?'} now, "
              f"{freq.get('min', '?')}-{freq.get('max', '?')} MHz "
              f"(boost {freq.get('boost', '?')})")
    summary = capability_summary(caps)
    print(f"Features : {summary['supported']}/{summary['total']} supported, "
          f"{summary['experimental_supported']} experimental")
    print(f"Profile  : {recommendation['preset']} {recommendation['resolution']} "
          f"FSR={recommendation['fsr']} GameMode={recommendation['gamemode']}")
    print(f"Thermal  : CPU {thermal.cpu_temp_c if thermal.cpu_temp_c is not None else '?'} C, "
          f"AC={'yes' if thermal.ac_online else 'no'}, "
          f"fan {thermal.fan_rpm if thermal.fan_rpm is not None else '?'} RPM")
    used = memory.get("ram_used_percent")
    print(f"Memory   : {used}% used, swap {memory.get('swap_used_percent')}% used, "
          f"zram {len(memory.get('zram', []))}")
    print(f"FrameGen : {'available' if lsfg.available else 'unavailable'} - {lsfg.reason}")
    if thermal.warnings:
        print()
        for warning in thermal.warnings:
            print(f"WARNING: {warning}")
    return 0


def cmd_wizard(args: argparse.Namespace) -> int:
    ctx = _load_context(fast=False)
    caps = build_capabilities(ctx)
    recommendation = recommended_profile(ctx, caps)
    summary = capability_summary(caps)
    print(f"GPUForge {__version__} - first-run setup")
    print("=" * 60)
    if ctx.gpu:
        print(f"GPU : {ctx.gpu.name} [{ctx.gpu.pci_id}] ({ctx.gpu.vendor})")
    else:
        print("GPU : not detected")
    print(
        f"CPU : {ctx.system.cpu_model} "
        f"({ctx.system.physical_cores}c/{ctx.system.logical_cores}t), "
        f"{human_mb(ctx.system.ram_total_mb)} RAM"
    )
    print(
        f"Capabilities: {summary['supported']}/{summary['total']} supported "
        f"({summary['experimental_supported']} experimental)"
    )
    print()
    print(
        f"Recommended: {recommendation['preset']} preset, "
        f"{recommendation['resolution']}, FSR={recommendation['fsr']}"
    )
    missing = [tool for tool in _TOOL_PACKAGES if not ctx.has_tool(tool)]
    if missing:
        packages = sorted({_TOOL_PACKAGES[tool] for tool in missing})
        print(f"Optional tools missing: {', '.join(missing)}")
        print(f"  sudo apt install {' '.join(packages)}")
    print()
    print("Next steps:")
    print("  gpuforge doctor")
    print("  gpuforge hardware --json")
    print("  gpuforge optimise --write")
    print("  gpuforge benchmark --duration 30 -- <game-command>")
    print("  gpuforge launch --render 960x540 -- <game-command>")
    return 0


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gpuforge",
        description="Universal low-end GPU performance optimisation layer for Linux.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "GPUForge never changes drivers, kernel parameters or system files.\n"
            "All optimisations are process-local environment variables/wrappers.\n"
        ),
    )
    parser.add_argument("--version", action="version", version=f"gpuforge {__version__}")
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("doctor", help="Check the system and optional tools")
    p.add_argument("--json", action="store_true")
    p.add_argument("--fast", action="store_true", help="Skip slower Vulkan/cache probes")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("hardware", help="Show detected hardware and drivers")
    p.add_argument("--json", action="store_true")
    p.add_argument("--fast", action="store_true")
    p.set_defaults(func=cmd_hardware)

    p = sub.add_parser("capabilities", help="List optimisations and whether they are supported")
    p.add_argument("--json", action="store_true")
    p.add_argument("--supported-only", action="store_true")
    p.add_argument("--fast", action="store_true")
    p.set_defaults(func=cmd_capabilities)

    p = sub.add_parser("optimise", help="Build (and optionally save) a recommended profile")
    p.add_argument("--game")
    p.add_argument("--preset")
    p.add_argument("--render")
    p.add_argument("--fsr", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--gamemode", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--hud", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--gamescope", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--experimental", action="store_true")
    p.add_argument("--env", action="append", default=[], metavar="KEY=VALUE")
    p.add_argument("--write", action="store_true", help="Write ~/.config/gpuforge/profile.json")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_optimise)

    p = sub.add_parser("profiles", help="List, inspect or create game profiles")
    p.add_argument("--json", action="store_true")
    p.add_argument("--installed", action="store_true", help="List installed Steam games")
    p.add_argument("--show", metavar="NAME")
    p.add_argument("--create", metavar="NAME")
    p.set_defaults(func=cmd_profiles)

    p = sub.add_parser("benchmark", help="Run a command under MangoHud and parse real FPS")
    p.add_argument("--duration", type=int, default=30)
    p.add_argument("--output")
    p.add_argument("--label")
    p.add_argument("--game")
    p.add_argument("--optimise", action="store_true", help="Apply the recommended env")
    p.add_argument("--experimental", action="store_true")
    p.add_argument("--wrapper", help="Optional wrapper executable, e.g. mangohud")
    p.add_argument("--env", action="append", default=[], metavar="KEY=VALUE")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_benchmark, command=[])

    p = sub.add_parser("compare", help="Compare two benchmark JSON results")
    p.add_argument("before")
    p.add_argument("after")
    p.add_argument("--output")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("launch", help="Build and run a game with safe wrappers")
    p.add_argument("--game")
    p.add_argument("--render")
    p.add_argument("--preset")
    p.add_argument("--fsr", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--gamemode", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--hud", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--gamescope", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--experimental", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_launch, command=[])

    p = sub.add_parser("framegen", help="Inspect or test optional frame generation")
    p.add_argument("action", choices=["status", "test"])
    p.add_argument("--duration", type=int, default=30)
    p.add_argument("--output")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_framegen, command=[])

    p = sub.add_parser("monitor", help="Live CPU/GPU/memory/thermal monitor")
    p.add_argument("--interval", type=float, default=1.0)
    p.add_argument("--duration", type=float)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_monitor)

    p = sub.add_parser("cache", help="Inspect or clear shader caches")
    p.add_argument("action", choices=["inspect", "clear"])
    p.add_argument("--which", default="mesa", choices=["mesa", "mesa_db", "vulkan"])
    p.add_argument("--yes", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_cache)

    p = sub.add_parser("restore", help="Remove GPUForge-generated profiles")
    p.add_argument("--yes", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_restore)

    p = sub.add_parser("report", help="Write a full diagnostic report")
    p.add_argument("--json", action="store_true")
    p.add_argument("--output")
    p.add_argument("--format", choices=["json", "text"], default="json")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("matrix", help="Show the hardware compatibility matrix")
    p.set_defaults(func=cmd_matrix)

    p = sub.add_parser("dashboard", help="Combined hardware, thermal and capability dashboard")
    p.add_argument("--json", action="store_true")
    p.add_argument("--fast", action="store_true")
    p.set_defaults(func=cmd_dashboard)

    p = sub.add_parser("memory", help="Show RAM/zram/pressure diagnostics")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_memory)

    p = sub.add_parser("install", help="Show or install optional dependencies")
    p.add_argument("--apply", action="store_true", help="Actually run apt-get (privileged)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_install)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    raw = list(sys.argv[1:] if argv is None else argv)
    # Split at the first standalone "--": options before it belong to GPUForge,
    # everything after it is the game command (and may contain its own flags).
    if "--" in raw:
        split = raw.index("--")
        head, tail = raw[:split], raw[split + 1 :]
    else:
        head, tail = raw, []
    args = parser.parse_args(head)
    if tail:
        if not hasattr(args, "command"):
            parser.error("this command does not accept a game command after --")
        args.command = tail
    if not getattr(args, "func", None):
        return cmd_wizard(args)
    try:
        return int(args.func(args))
    except (ResolutionError, ValueError, CacheError, RestoreError, RuntimeError) as exc:
        print(f"gpuforge: error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("gpuforge: interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
