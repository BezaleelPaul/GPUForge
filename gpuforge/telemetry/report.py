"""Build human and machine readable reports."""

from __future__ import annotations

import json
from pathlib import Path

from gpuforge.capabilities.context import Context
from gpuforge.capabilities.registry import (
    Capability,
    build,
    recommended_profile,
    summary,
)
from gpuforge.compatibility.matrix import evaluate
from gpuforge.core.util import now_iso
from gpuforge.drivers.mesa import summary as driver_summary
from gpuforge.framegen.lsfg import detect_lsfg
from gpuforge.memory.meminfo import read as read_memory
from gpuforge.memory.meminfo import recommendations as memory_recommendations


def build_report(ctx: Context, caps: list[Capability] | None = None) -> dict:
    caps = caps if caps is not None else build(ctx)
    profile = recommended_profile(ctx, caps)
    gpu = ctx.gpu
    lsfg = detect_lsfg()
    memory = read_memory()
    limitations: list[str] = []
    if not ctx.has_tool("gamescope"):
        limitations.append("Gamescope is not installed; its FSR upscaler is unavailable.")
    if not lsfg.available:
        limitations.append("LSFG-VK is not installed; frame generation is unavailable.")
    if gpu and gpu.vendor == "intel" and "620" in gpu.name:
        limitations.append(
            "Intel HD 620 is an entry-level iGPU; frame generation is not recommended and "
            "AAA titles need 720p-class rendering."
        )
    if not ctx.has_tool("steam"):
        limitations.append("Steam was not found; Proton FSR and per-game Steam launch are limited.")
    if not ctx.has_tool("mangohud"):
        limitations.append("MangoHud is missing; real FPS/frame-time measurement is limited.")
    if not ctx.has_vulkan():
        limitations.append("No Vulkan device detected; Vulkan-only features are unavailable.")
    limitations.append(
        "MangoHud CSV logging is reliable for Vulkan applications in this build; OpenGL "
        "logging may produce no data."
    )

    return {
        "schema_version": 1,
        "tool": "gpuforge",
        "generated_at": now_iso(),
        "hardware": ctx.report.to_dict(),
        "drivers": driver_summary(gpu),
        "compatibility": evaluate(gpu),
        "capabilities": {
            "summary": summary(caps),
            "items": [cap.to_dict() for cap in caps],
        },
        "recommended_profile": profile,
        "framegen": lsfg.to_dict(),
        "memory": {"readings": memory, "notes": memory_recommendations(memory)},
        "limitations": limitations,
    }


def format_report(report: dict) -> str:
    hardware = report.get("hardware", {})
    system = hardware.get("system", {})
    gpus = hardware.get("gpus", [])
    display = hardware.get("display", {})
    caps = report.get("capabilities", {})
    profile = report.get("recommended_profile", {})
    framegen = report.get("framegen", {})

    lines: list[str] = []
    lines.append("GPUForge report")
    lines.append("=" * 60)
    lines.append(f"Generated : {report.get('generated_at', '')}")
    lines.append(f"System    : {system.get('distro', '')} / {system.get('kernel', '')}")
    lines.append(
        f"CPU       : {system.get('cpu_model', '')} "
        f"({system.get('physical_cores')}c/{system.get('logical_cores')}t)"
    )
    lines.append(
        f"RAM       : {system.get('ram_total_mb')} MiB total, "
        f"{system.get('ram_available_mb')} MiB available"
    )
    for gpu in gpus:
        vulkan = gpu.get("vulkan", {}) or {}
        opengl = gpu.get("opengl", {}) or {}
        lines.append(
            f"GPU       : {gpu.get('name')} [{gpu.get('pci_id')}] "
            f"driver={gpu.get('driver') or '?'}"
        )
        lines.append(
            f"            OpenGL: {opengl.get('version') or 'n/a'} | "
            f"Vulkan: {vulkan.get('api_version') or 'n/a'}"
        )
    lines.append(
        f"Display   : {display.get('width')}x{display.get('height')} @ "
        f"{display.get('refresh_hz') or '?'} Hz ({system.get('session_type')})"
    )
    lines.append("")
    caps_summary = caps.get("summary", {})
    lines.append(
        f"Capabilities: {caps_summary.get('supported')}/{caps_summary.get('total')} supported "
        f"({caps_summary.get('experimental_supported')} experimental)"
    )
    for item in caps.get("items", []):
        mark = "YES" if item.get("supported") else "no "
        lines.append(f"  [{mark}] {item.get('id'):<32} {item.get('name')}")
        if not item.get("supported"):
            lines.append(f"        reason: {item.get('reason')}")
    lines.append("")
    lines.append("Recommended profile")
    lines.append(f"  preset      : {profile.get('preset')}")
    lines.append(f"  render      : {profile.get('resolution')}")
    lines.append(f"  FSR         : {profile.get('fsr')} (strength {profile.get('fsr_strength')})")
    lines.append(f"  GameMode    : {profile.get('gamemode')}")
    lines.append(f"  MangoHud    : {profile.get('mangohud')}")
    lines.append(f"  Gamescope   : {profile.get('gamescope')}")
    if profile.get("env"):
        lines.append("  env         :")
        for key, value in sorted(profile["env"].items()):
            lines.append(f"    {key}={value}")
    for note in profile.get("notes", []):
        lines.append(f"  note: {note}")
    lines.append("")
    lines.append(
        f"Frame generation: {'available' if framegen.get('available') else 'UNAVAILABLE'} "
        f"- {framegen.get('reason')}"
    )
    lines.append("")
    lines.append("Limitations")
    for limitation in report.get("limitations", []):
        lines.append(f"  - {limitation}")
    return "\n".join(lines)


def write_report(report: dict, path: str | Path, fmt: str = "json") -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "text":
        target.write_text(format_report(report) + "\n", encoding="utf-8")
    else:
        target.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return target
