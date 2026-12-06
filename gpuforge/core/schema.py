"""Typed containers for detection data and capability results."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


def _clean(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _clean(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(item) for item in value]
    if hasattr(value, "to_dict"):
        return value.to_dict()
    return value


@dataclass
class GpuInfo:
    vendor: str
    name: str
    pci_id: str
    driver: str = ""
    integrated: bool | None = None
    vram_mb: int | None = None
    shared_memory: bool = False
    render_node: str | None = None
    frequency: dict[str, Any] = field(default_factory=dict)
    opengl: dict[str, Any] = field(default_factory=dict)
    vulkan: dict[str, Any] = field(default_factory=dict)
    extensions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return _clean(asdict(self))


@dataclass
class SystemInfo:
    cpu_model: str = "unknown"
    physical_cores: int | None = None
    logical_cores: int | None = None
    ram_total_mb: int | None = None
    ram_available_mb: int | None = None
    swap_total_mb: int | None = None
    kernel: str = ""
    distro: str = ""
    desktop: str = ""
    session_type: str = ""
    power_profile: str = ""
    ac_online: bool | None = None
    battery_percent: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return _clean(asdict(self))


@dataclass
class DisplayOutput:
    name: str
    connected: bool
    width: int | None = None
    height: int | None = None
    refresh_hz: float | None = None
    primary: bool = False

    def to_dict(self) -> dict[str, Any]:
        return _clean(asdict(self))


@dataclass
class DisplayInfo:
    outputs: list[DisplayOutput] = field(default_factory=list)
    width: int | None = None
    height: int | None = None
    refresh_hz: float | None = None
    compositor: str = ""
    scale: float = 1.0

    def to_dict(self) -> dict[str, Any]:
        return _clean(asdict(self))


@dataclass
class ToolInfo:
    name: str
    available: bool
    path: str | None = None
    version: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return _clean(asdict(self))


@dataclass
class ThermalInfo:
    cpu_temp_c: float | None = None
    gpu_temp_c: float | None = None
    fan_rpm: int | None = None
    ac_online: bool | None = None
    battery_percent: int | None = None
    power_profile: str = ""
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return _clean(asdict(self))


@dataclass
class CacheInfo:
    name: str
    path: str
    size_bytes: int | None = None
    exists: bool = False

    def to_dict(self) -> dict[str, Any]:
        return _clean(asdict(self))


@dataclass
class DetectionReport:
    timestamp: str = ""
    system: SystemInfo = field(default_factory=SystemInfo)
    gpus: list[GpuInfo] = field(default_factory=list)
    display: DisplayInfo = field(default_factory=DisplayInfo)
    tools: dict[str, ToolInfo] = field(default_factory=dict)
    vulkan_layers: list[str] = field(default_factory=list)
    thermal: ThermalInfo = field(default_factory=ThermalInfo)
    caches: list[CacheInfo] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def primary_gpu(self) -> GpuInfo | None:
        physical = [gpu for gpu in self.gpus if gpu.vendor != "unknown"]
        for gpu in physical:
            if gpu.integrated:
                return gpu
        return physical[0] if physical else (self.gpus[0] if self.gpus else None)

    def tool(self, name: str) -> ToolInfo:
        return self.tools.get(name, ToolInfo(name=name, available=False))

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["tools"] = {key: tool.to_dict() for key, tool in self.tools.items()}
        data["gpus"] = [gpu.to_dict() for gpu in self.gpus]
        data["display"] = self.display.to_dict()
        data["thermal"] = self.thermal.to_dict()
        data["caches"] = [cache.to_dict() for cache in self.caches]
        return _clean(data)
