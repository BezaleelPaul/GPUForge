"""Shared fixtures for GPUForge tests."""

from __future__ import annotations

from gpuforge.capabilities.context import Context
from gpuforge.core.schema import (
    CacheInfo,
    DetectionReport,
    DisplayInfo,
    DisplayOutput,
    GpuInfo,
    SystemInfo,
    ThermalInfo,
    ToolInfo,
)
from gpuforge.framegen.lsfg import LsfgStatus


def make_report(
    vendor: str = "intel",
    name: str = "Mesa Intel(R) HD Graphics 620 (KBL GT2)",
    pci_id: str = "8086:5916",
    integrated: bool = True,
    has_opengl: bool = True,
    has_vulkan: bool = True,
    tools: dict[str, bool] | None = None,
    layers: list[str] | None = None,
    gpus: list[GpuInfo] | None = None,
) -> DetectionReport:
    opengl = {}
    if has_opengl:
        opengl = {
            "vendor": "Intel",
            "renderer": name,
            "version": "4.6 (Compatibility Profile) Mesa 26.0.8",
            "video_memory_mb": 7816,
            "unified_memory": True,
        }
    vulkan = {}
    if has_vulkan:
        vulkan = {
            "api_version": "1.4.335",
            "driver_version": "26.0.8",
            "vendor_id": "0x8086" if vendor == "intel" else "0x1002",
            "device_id": "0x5916",
            "device_type": "PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU",
            "name": name,
            "driver_name": "Intel open-source Mesa driver",
            "driver_info": "Mesa 26.0.8",
        }
    gpu = GpuInfo(
        vendor=vendor,
        name=name,
        pci_id=pci_id,
        driver="i915" if vendor == "intel" else "amdgpu",
        integrated=integrated,
        vram_mb=7816 if integrated else 4096,
        shared_memory=integrated,
        render_node="/dev/dri/renderD128",
        opengl=opengl,
        vulkan=vulkan,
        extensions=["VK_KHR_swapchain"],
    )
    available = {
        "mangohud": True,
        "gamemoderun": True,
        "gamescope": False,
        "steam": True,
        "vulkaninfo": True,
        "glxinfo": True,
    }
    if tools:
        available.update(tools)
    tool_infos = {
        key: ToolInfo(name=key, available=value, path=f"/usr/bin/{key}" if value else None)
        for key, value in available.items()
    }
    return DetectionReport(
        timestamp="2026-01-01T00:00:00",
        system=SystemInfo(
            cpu_model="Intel Core i5-7300U",
            physical_cores=2,
            logical_cores=4,
            ram_total_mb=7816,
            ram_available_mb=3500,
            swap_total_mb=7816,
            kernel="7.0.0-44-generic",
            distro="Ubuntu 26.04 LTS",
            desktop="ubuntu:GNOME",
            session_type="wayland",
            power_profile="balanced",
            ac_online=True,
            battery_percent=100,
        ),
        gpus=gpus or [gpu],
        display=DisplayInfo(
            outputs=[DisplayOutput(name="eDP-1", connected=True, width=1920, height=1080, refresh_hz=60.0, primary=True)],
            width=1920,
            height=1080,
            refresh_hz=60.0,
            compositor="ubuntu:GNOME",
        ),
        tools=tool_infos,
        vulkan_layers=layers or [],
        thermal=ThermalInfo(cpu_temp_c=50.0, ac_online=True, battery_percent=100),
        caches=[CacheInfo(name="Mesa GL shader cache", path="/tmp/cache", size_bytes=1024, exists=True)],
    )


def make_context(**kwargs) -> Context:
    return Context(make_report(**kwargs))


def fake_lsfg(available: bool = False) -> LsfgStatus:
    return LsfgStatus(
        available=available,
        reason=(
            "fake LSFG detected"
            if available
            else "No lsfg-vk installation found. Frame generation is unavailable."
        ),
        executable="/usr/bin/lsfg-vk" if available else None,
        layer_names=["VK_LAYER_LSFG_VK_frame_generation"] if available else [],
    )
