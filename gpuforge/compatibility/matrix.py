"""Hardware compatibility matrix (informational, not a promise of FPS)."""

from __future__ import annotations

from typing import Any

MATRIX: list[dict[str, Any]] = [
    {
        "vendor": "intel",
        "models": ["HD Graphics 620", "5916", "5917"],
        "driver": "Mesa iris (OpenGL) + ANV (Vulkan)",
        "supported": [
            "hardware detection",
            "resolution scaling",
            "Mesa shader cache",
            "mesa_glthread",
            "GameMode",
            "MangoHud telemetry",
            "FSR 1.0 via Proton or Gamescope",
        ],
        "not_recommended": ["LSFG-VK frame generation", "high-quality MSAA", "native 1080p in AAA titles"],
        "notes": "Dual-core/4-thread CPU + shared memory is the limiting factor. 960x540-1024x576 or 720p is realistic.",
    },
    {
        "vendor": "intel",
        "models": ["Iris Plus Graphics 640", "650", "5926", "5927"],
        "driver": "Mesa iris + ANV",
        "supported": ["all Intel features above"],
        "not_recommended": ["frame generation"],
        "notes": "More GPU headroom than HD 620; native 720p is often viable.",
    },
    {
        "vendor": "amd",
        "models": ["Vega integrated", "RDNA integrated", "Polaris", "RDNA discrete"],
        "driver": "amdgpu + Mesa RADV/radeonsi",
        "supported": ["detection", "RADV", "mesa_glthread", "FSR", "GameMode", "MangoHud"],
        "not_recommended": ["forced overclocking", "unsupported RADV_PERFTEST flags"],
        "notes": "Use RADV; verify the active Vulkan ICD before enabling tweaks.",
    },
    {
        "vendor": "nvidia",
        "models": ["GeForce 930MX", "GeForce GTX/RTX"],
        "driver": "NVIDIA proprietary (or nouveau)",
        "supported": ["detection", "shader disk cache", "threaded GL", "PRIME offload", "NVAPI"],
        "not_recommended": ["frame generation on unsupported GPUs", "blind PRIME offload"],
        "notes": "Nouveau performance is far below the proprietary driver; verify which is loaded.",
    },
    {
        "vendor": "generic",
        "models": ["unknown"],
        "driver": "unknown",
        "supported": ["detection", "GameMode", "MangoHud", "resolution scaling"],
        "not_recommended": ["vendor-specific environment variables"],
        "notes": "Conservative mode; benchmark before changing anything.",
    },
]


def find(vendor: str, name: str = "", pci_id: str = "") -> dict[str, Any]:
    needle = f"{name} {pci_id}".lower()
    for entry in MATRIX:
        if entry["vendor"] != vendor:
            continue
        for model in entry["models"]:
            if model.lower() in needle:
                return entry
    for entry in MATRIX:
        if entry["vendor"] == vendor:
            return entry
    return MATRIX[-1]


def evaluate(gpu) -> dict[str, Any]:
    if gpu is None:
        return dict(MATRIX[-1], matched_model="no GPU detected")
    entry = find(gpu.vendor, gpu.name, gpu.pci_id)
    return dict(entry, matched_model=gpu.name, pci_id=gpu.pci_id)


def format_matrix() -> str:
    lines: list[str] = []
    for entry in MATRIX:
        lines.append(f"{entry['vendor'].upper()}: {', '.join(entry['models'])}")
        lines.append(f"  driver: {entry['driver']}")
        lines.append(f"  supported: {', '.join(entry['supported'])}")
        lines.append(f"  avoid: {', '.join(entry['not_recommended'])}")
        lines.append(f"  notes: {entry['notes']}")
        lines.append("")
    return "\n".join(lines).rstrip()
