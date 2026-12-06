"""NVIDIA GPU adapter (proprietary driver / PRIME)."""

from __future__ import annotations

from adapters.base import OptimizationSpec

VENDOR = "nvidia"
DISPLAY_NAME = "NVIDIA"

SPECS: tuple[OptimizationSpec, ...] = (
    OptimizationSpec(
        id="nvidia.shader_cache",
        name="NVIDIA persistent shader cache",
        category="shader",
        vendor=VENDOR,
        description="Keeps the GLSL shader disk cache and avoids pruning it on startup.",
        expected_benefit="Fewer first-run shader compilation hitches.",
        potential_cost="Disk usage grows until manually cleaned.",
        risk="low",
        env={
            "__GL_SHADER_DISK_CACHE": "1",
            "__GL_SHADER_DISK_CACHE_SKIP_CLEANUP": "1",
        },
        requires=("NVIDIA proprietary driver",),
    ),
    OptimizationSpec(
        id="nvidia.threaded_gl",
        name="NVIDIA threaded OpenGL optimisations",
        category="rendering",
        vendor=VENDOR,
        description="Enables the proprietary driver's threaded OpenGL optimisations.",
        expected_benefit="Better CPU utilisation in OpenGL titles.",
        potential_cost="Rare visual glitches in old applications.",
        risk="low",
        env={"__GL_THREADED_OPTIMIZATIONS": "1"},
        requires=("NVIDIA proprietary driver",),
    ),
    OptimizationSpec(
        id="nvidia.prime_offload",
        name="PRIME render offload",
        category="rendering",
        vendor=VENDOR,
        description="Runs the game on the discrete NVIDIA GPU in a hybrid laptop.",
        expected_benefit="Uses the much faster discrete GPU instead of the iGPU.",
        potential_cost="Higher power draw and heat; needs a working PRIME setup.",
        risk="medium",
        env={
            "__NV_PRIME_RENDER_OFFLOAD": "1",
            "__GLX_VENDOR_LIBRARY_NAME": "nvidia",
            "__VK_LAYER_NV_optimus": "NVIDIA_only",
        },
        requires=("NVIDIA discrete GPU", "Hybrid graphics", "PRIME configured"),
    ),
    OptimizationSpec(
        id="nvidia.nvapi",
        name="NVAPI in Proton/DXVK",
        category="compatibility",
        vendor=VENDOR,
        description="Enables NVAPI paths in Proton and DXVK for supported titles.",
        expected_benefit="Fixes some NVIDIA-specific rendering or performance issues.",
        potential_cost="Can regress a few titles; test per game.",
        risk="medium",
        env={"PROTON_ENABLE_NVAPI": "1", "DXVK_ENABLE_NVAPI": "1"},
        requires=("NVIDIA GPU", "Proton/DXVK"),
    ),
)


def matches(gpu) -> bool:
    return getattr(gpu, "vendor", "") == VENDOR


def recommended_profile(report) -> dict:
    gpu = report.primary_gpu
    discrete = bool(gpu and gpu.integrated is False)
    return {
        "preset": "balanced" if not discrete else "quality",
        "resolution": "1024x576" if not discrete else "native",
        "fsr": True,
        "fsr_strength": 2,
        "gamemode": True,
        "mangohud": True,
        "gamescope": True,
        "env": {
            "__GL_SHADER_DISK_CACHE": "1",
            "__GL_SHADER_DISK_CACHE_SKIP_CLEANUP": "1",
            "__GL_THREADED_OPTIMIZATIONS": "1",
        },
        "notes": [
            "Verify which GPU is actually rendering with `gpuforge hardware --json`.",
            "PRIME offload needs a working hybrid setup; do not force it blindly.",
        ],
    }
