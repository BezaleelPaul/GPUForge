"""AMD GPU adapter (Mesa RADV / amdgpu)."""

from __future__ import annotations

from adapters.base import OptimizationSpec

VENDOR = "amd"
DISPLAY_NAME = "AMD"

SPECS: tuple[OptimizationSpec, ...] = (
    OptimizationSpec(
        id="amd.mesa_glthread",
        name="Mesa threaded OpenGL dispatch",
        category="rendering",
        vendor=VENDOR,
        description="Threaded Mesa GL dispatch for CPU-bound OpenGL titles.",
        expected_benefit="Better CPU-side frame pacing on OpenGL games.",
        potential_cost="Extra CPU use; rare compatibility issues.",
        risk="low",
        env={"mesa_glthread": "true"},
        requires=("AMD GPU", "Mesa OpenGL driver"),
    ),
    OptimizationSpec(
        id="amd.radv",
        name="Force the RADV Vulkan driver",
        category="rendering",
        vendor=VENDOR,
        description="Selects Mesa RADV explicitly when multiple Vulkan ICDs are installed.",
        expected_benefit="Avoids accidentally using a slower/legacy Vulkan ICD.",
        potential_cost="No benefit on single-ICD systems.",
        risk="low",
        env={"AMD_VULKAN_ICD": "RADV"},
        requires=("AMD GPU", "Mesa Vulkan (RADV)"),
    ),
    OptimizationSpec(
        id="amd.vk_present_immediate",
        name="Vulkan immediate present mode",
        category="latency",
        vendor=VENDOR,
        description="Requests immediate presentation (tearing allowed) for lower latency.",
        expected_benefit="Lower latency when the title does not need vsync.",
        potential_cost="Tearing; may be ignored.",
        risk="medium",
        env={"MESA_VK_WSI_PRESENT_MODE": "immediate"},
        requires=("AMD Vulkan (RADV)",),
        experimental=True,
    ),
)


def matches(gpu) -> bool:
    return getattr(gpu, "vendor", "") == VENDOR


def recommended_profile(report) -> dict:
    gpu = report.primary_gpu
    integrated = bool(gpu and gpu.integrated)
    return {
        "preset": "balanced" if integrated else "native",
        "resolution": "1024x576" if integrated else "native",
        "fsr": True,
        "fsr_strength": 2,
        "gamemode": True,
        "mangohud": True,
        "gamescope": True,
        "env": {"mesa_glthread": "true", "AMD_VULKAN_ICD": "RADV"},
        "notes": [
            "Benchmark each preset; do not assume the lowest resolution is fastest.",
            "RADV is the expected driver; verify with `gpuforge hardware`.",
        ],
    }
