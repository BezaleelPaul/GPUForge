"""Mesa / driver introspection."""

from __future__ import annotations

import re

from gpuforge.core.schema import GpuInfo


def mesa_version(gpu: GpuInfo | None) -> str | None:
    if gpu is None:
        return None
    haystacks = [
        str(gpu.opengl.get("version", "")),
        str(gpu.opengl.get("renderer", "")),
        str(gpu.vulkan.get("driver_info", "")),
        str(gpu.vulkan.get("driver_name", "")),
    ]
    for text in haystacks:
        match = re.search(r"Mesa\s+([0-9][0-9A-Za-z.\-+~]*)", text)
        if match:
            return match.group(1)
    return None


def is_mesa(gpu: GpuInfo | None) -> bool:
    return mesa_version(gpu) is not None


def driver_kind(gpu: GpuInfo | None) -> str:
    if gpu is None:
        return "unknown"
    vendor = gpu.vendor
    if vendor == "intel":
        return "Mesa iris (OpenGL) + ANV (Vulkan)" if is_mesa(gpu) else "Intel driver"
    if vendor == "amd":
        return "Mesa radeonsi (OpenGL) + RADV (Vulkan)" if is_mesa(gpu) else "amdgpu"
    if vendor == "nvidia":
        if gpu.driver == "nouveau":
            return "nouveau (open source)"
        return "NVIDIA proprietary"
    return gpu.driver or "unknown"


def summary(gpu: GpuInfo | None) -> dict:
    return {
        "kind": driver_kind(gpu),
        "mesa_version": mesa_version(gpu),
        "kernel_driver": gpu.driver if gpu else None,
        "opengl": (gpu.opengl or {}).get("version") if gpu else None,
        "vulkan": (gpu.vulkan or {}).get("api_version") if gpu else None,
        "vulkan_driver": (gpu.vulkan or {}).get("driver_name") if gpu else None,
    }
