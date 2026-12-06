"""Intel GPU adapter, tuned first for Kaby Lake HD Graphics 620."""

from __future__ import annotations

from adapters.base import OptimizationSpec

VENDOR = "intel"
DISPLAY_NAME = "Intel"

# Device IDs covered by the first profile.  0x5916 is the HD 620 in the
# Dell Latitude 5480 used for development.
SUPPORTED_DEVICE_IDS = {
    "5916": "HD Graphics 620 (Kaby Lake-U GT2)",
    "5917": "HD Graphics 620 (Kaby Lake-U GT2)",
    "5926": "Iris Plus Graphics 640 (Kaby Lake)",
    "5927": "Iris Plus Graphics 650 (Kaby Lake)",
}

SPECS: tuple[OptimizationSpec, ...] = (
    OptimizationSpec(
        id="intel.mesa_glthread",
        name="Mesa threaded OpenGL dispatch",
        category="rendering",
        vendor=VENDOR,
        description=(
            "Moves OpenGL command submission to a worker thread so the game thread "
            "spends less time serialising driver work."
        ),
        expected_benefit=(
            "Small-to-moderate FPS gain and better frame pacing in CPU-bound OpenGL "
            "games; most useful on 2-core/4-thread CPUs like the i5-7300U."
        ),
        potential_cost="Slightly higher CPU and memory use; a few old GL apps dislike it.",
        risk="low",
        env={"mesa_glthread": "true"},
        requires=("Intel GPU", "Mesa OpenGL driver", "OpenGL game"),
    ),
    OptimizationSpec(
        id="intel.shader_cache",
        name="Persistent Mesa shader cache",
        category="shader",
        vendor=VENDOR,
        description=(
            "Raises the on-disk Mesa shader cache ceiling so compiled shaders survive "
            "across runs and levels."
        ),
        expected_benefit="Fewer shader-compilation hitches after the first run.",
        potential_cost="Up to 4 GiB of disk in the cache directory.",
        risk="low",
        env={"MESA_SHADER_CACHE_MAX_SIZE": "4G"},
        requires=("Mesa driver",),
        rollback="Unset MESA_SHADER_CACHE_MAX_SIZE (the default cache limit applies).",
    ),
    OptimizationSpec(
        id="intel.vk_present_immediate",
        name="Vulkan immediate present mode",
        category="latency",
        vendor=VENDOR,
        description=(
            "Asks Mesa's ANV Vulkan driver to use immediate presentation instead of "
            "FIFO/vsync when the application allows it."
        ),
        expected_benefit="Lower input latency and an uncapped render rate in some Vulkan titles.",
        potential_cost="Visible screen tearing; some titles ignore the requested mode.",
        risk="medium",
        env={"MESA_VK_WSI_PRESENT_MODE": "immediate"},
        requires=("Intel Vulkan (ANV)", "Vulkan game"),
        experimental=True,
    ),
    OptimizationSpec(
        id="intel.anv_queue_thread",
        name="Disable ANV extra queue thread",
        category="scheduling",
        vendor=VENDOR,
        description=(
            "Disables one of ANV's submission helper threads on very small CPUs to "
            "reduce context switching."
        ),
        expected_benefit="Occasionally smoother latency on 2-core CPUs.",
        potential_cost="Can reduce Vulkan throughput; behaviour is driver-version specific.",
        risk="medium",
        env={"ANV_QUEUE_THREAD_DISABLE": "1"},
        requires=("Intel Vulkan (ANV)",),
        experimental=True,
    ),
)


def matches(gpu) -> bool:
    return getattr(gpu, "vendor", "") == VENDOR


def recommended_profile(report) -> dict:
    """Starting profile for integrated Intel graphics (HD 620 first)."""
    gpu = report.primary_gpu
    device_id = ""
    if gpu and ":" in gpu.pci_id:
        device_id = gpu.pci_id.split(":", 1)[1]
    known = device_id in SUPPORTED_DEVICE_IDS
    return {
        "preset": "performance",
        "resolution": "960x540",
        "fsr": True,
        "fsr_strength": 2,
        "gamemode": True,
        "mangohud": True,
        "gamescope": True,
        "env": {
            "MESA_SHADER_CACHE_MAX_SIZE": "4G",
            "mesa_glthread": "true",
        },
        "notes": [
            "Starts at 960x540 and upscales to the display resolution; raise to native if FPS allows.",
            f"Device {device_id or 'unknown'} is {'a known' if known else 'an unknown'} Intel profile target.",
            "Frame generation is not recommended on HD 620; see `gpuforge framegen status`.",
        ],
    }
