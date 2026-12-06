"""Vendor-neutral optimisations and wrappers."""

from __future__ import annotations

from adapters.base import OptimizationSpec

VENDOR = "generic"
DISPLAY_NAME = "Generic"

SPECS: tuple[OptimizationSpec, ...] = (
    OptimizationSpec(
        id="generic.gamemode",
        name="Feral GameMode",
        category="scheduling",
        vendor=VENDOR,
        description=(
            "Wraps the game with GameMode, which temporarily requests a performance "
            "CPU/GPU profile while the process runs."
        ),
        expected_benefit="Better frame pacing and slightly higher clocks on CPU-bound titles.",
        potential_cost="Higher power/heat while active; it does not raise maximum FPS by itself.",
        risk="low",
        command_prefix=("gamemoderun",),
        requires=("gamemoderun",),
    ),
    OptimizationSpec(
        id="generic.mangohud",
        name="MangoHud telemetry",
        category="telemetry",
        vendor=VENDOR,
        description="Displays/logs FPS, frame time, GPU/CPU load, RAM and temperatures.",
        expected_benefit="Makes real FPS, 1% lows and frame-time consistency measurable.",
        potential_cost="Small rendering overhead; disable for the cleanest run.",
        risk="low",
        env={"MANGOHUD": "1"},
        command_prefix=("mangohud",),
        requires=("mangohud",),
        benchmark_required=False,
    ),
    OptimizationSpec(
        id="generic.proton_fsr",
        name="Proton FSR 1.0 upscaling",
        category="upscaling",
        vendor=VENDOR,
        description=(
            "Asks Proton/Wine to render at a lower internal resolution and upscale with "
            "AMD FidelityFX Super Resolution 1.0."
        ),
        expected_benefit="Large FPS gain when GPU-bound, because far fewer pixels are shaded.",
        potential_cost="Softer image and blurrier UI text; only applies to Proton/Wine games.",
        risk="low",
        env={"WINE_FULLSCREEN_FSR": "1", "WINE_FULLSCREEN_FSR_STRENGTH": "2"},
        requires=("Proton or Wine", "Fullscreen or borderless game"),
    ),
    OptimizationSpec(
        id="generic.gamescope_fsr",
        name="Gamescope FSR upscaling",
        category="upscaling",
        vendor=VENDOR,
        description=(
            "Runs the game through Gamescope at a lower render resolution and upscales "
            "to the display with FSR."
        ),
        expected_benefit="Resolution-independent FPS gain for Vulkan/GL games.",
        potential_cost="Compositor overhead, possible input-latency increase; needs Gamescope.",
        risk="medium",
        requires=("gamescope", "Vulkan or OpenGL game"),
    ),
    OptimizationSpec(
        id="generic.anti_lag",
        name="Mesa anti-lag Vulkan layer",
        category="latency",
        vendor=VENDOR,
        description="Enables the VK_AMD_anti_lag implementation shipped with Mesa.",
        expected_benefit="Reduced input latency in titles that support the extension.",
        potential_cost="No effect in unsupported titles; experimental.",
        risk="medium",
        env={"VK_INSTANCE_LAYERS": "VK_LAYER_MESA_anti_lag"},
        requires=("Mesa Vulkan", "VK_LAYER_MESA_anti_lag"),
        experimental=True,
    ),
    OptimizationSpec(
        id="generic.vblank_off",
        name="Disable vsync (measurement only)",
        category="benchmarking",
        vendor=VENDOR,
        description=(
            "Removes the vsync cap so you can see the real render rate. Only for "
            "benchmarking, never for normal play."
        ),
        expected_benefit="Reveals genuine uncapped FPS and frame time.",
        potential_cost="Screen tearing and wasted power; not a gameplay optimisation.",
        risk="low",
        env={"vblank_mode": "0"},
        requires=("OpenGL game",),
        benchmark_only=True,
        benchmark_required=False,
    ),
    OptimizationSpec(
        id="framegen.lsfg_vk",
        name="LSFG-VK frame generation",
        category="framegen",
        vendor=VENDOR,
        description=(
            "Optional Vulkan frame-interpolation layer. Generated frames are NOT "
            "game-rendered FPS and add latency."
        ),
        expected_benefit="Higher displayed frame rate on supported hardware.",
        potential_cost="Added latency, artefacts, and no gain in real render throughput.",
        risk="high",
        requires=("LSFG-VK installed", "Supported Vulkan GPU"),
        experimental=True,
    ),
)


def matches(gpu) -> bool:  # pragma: no cover - generic matches nothing by itself
    return False


def recommended_profile(report) -> dict:
    return {
        "preset": "balanced",
        "resolution": "native",
        "fsr": False,
        "gamemode": True,
        "mangohud": True,
        "gamescope": False,
        "env": {},
        "notes": ["Unknown or generic GPU: start conservative and benchmark before changing settings."],
    }
