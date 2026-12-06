"""Detection context passed to capability checks and renderers."""

from __future__ import annotations

from dataclasses import dataclass

from gpuforge.core.schema import DetectionReport, GpuInfo, SystemInfo, ToolInfo


@dataclass
class Context:
    report: DetectionReport

    @property
    def gpu(self) -> GpuInfo | None:
        return self.report.primary_gpu

    @property
    def system(self) -> SystemInfo:
        return self.report.system

    @property
    def tools(self) -> dict[str, ToolInfo]:
        return self.report.tools

    @property
    def vulkan_layers(self) -> list[str]:
        return self.report.vulkan_layers

    def tool(self, name: str) -> ToolInfo:
        return self.report.tool(name)

    def has_tool(self, name: str) -> bool:
        return self.report.tool(name).available

    def gpu_vendors(self) -> set[str]:
        return {gpu.vendor for gpu in self.report.gpus if gpu.vendor != "unknown"}

    def has_vulkan(self) -> bool:
        gpu = self.gpu
        return bool(gpu and gpu.vulkan and gpu.vulkan.get("device_type"))

    def has_opengl(self) -> bool:
        gpu = self.gpu
        return bool(gpu and gpu.opengl and gpu.opengl.get("renderer"))

    def is_mesa(self) -> bool:
        gpu = self.gpu
        if not gpu:
            return False
        haystack = " ".join(
            str(value)
            for value in (
                gpu.opengl.get("version", ""),
                gpu.opengl.get("renderer", ""),
                gpu.vulkan.get("driver_name", ""),
                gpu.vulkan.get("driver_info", ""),
            )
        )
        return "mesa" in haystack.lower()
