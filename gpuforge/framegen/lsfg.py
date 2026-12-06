"""Detect the optional LSFG-VK frame-generation layer.

GPUForge never claims frame generation works unless it can see a real
installation.  Interpolated frames are always reported separately from
game-rendered FPS.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from gpuforge.core.util import read_text, run, which

_LAYER_DIRS = (
    Path("/usr/share/vulkan/implicit_layer.d"),
    Path("/usr/share/vulkan/explicit_layer.d"),
    Path("/usr/local/share/vulkan/implicit_layer.d"),
    Path.home() / ".local/share/vulkan/implicit_layer.d",
    Path.home() / ".local/share/vulkan/explicit_layer.d",
)


@dataclass
class LsfgStatus:
    available: bool
    reason: str
    version: str | None = None
    executable: str | None = None
    libraries: list[str] = field(default_factory=list)
    layer_names: list[str] = field(default_factory=list)
    config_paths: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _scan_libraries() -> list[str]:
    roots = [Path("/usr/lib"), Path("/usr/local/lib"), Path.home() / ".local/lib"]
    found: list[str] = []
    for root in roots:
        if not root.exists():
            continue
        for path in root.glob("**/liblsfg-vk*.so*"):
            found.append(str(path))
    return sorted(set(found))


def _scan_layers() -> list[str]:
    names: list[str] = []
    for directory in _LAYER_DIRS:
        if not directory.exists():
            continue
        for manifest in sorted(directory.glob("*.json")):
            text = read_text(manifest)
            if "lsfg" not in text.lower():
                continue
            try:
                payload = json.loads(text)
            except json.JSONDecodeError:
                names.append(manifest.name)
                continue
            layer = payload.get("layer") if isinstance(payload, dict) else None
            if isinstance(layer, dict) and layer.get("name"):
                names.append(str(layer["name"]))
            else:
                names.append(manifest.name)
    return sorted(set(names))


def _scan_configs() -> list[str]:
    candidates = [
        Path.home() / ".config/lsfg-vk",
        Path.home() / ".local/share/lsfg-vk",
        Path.home() / ".config/lsfg-vk/conf.toml",
    ]
    return [str(path) for path in candidates if path.exists()]


def detect_lsfg() -> LsfgStatus:
    executable = which("lsfg-vk")
    libraries = _scan_libraries()
    layers = _scan_layers()
    configs = _scan_configs()
    available = bool(executable or libraries or layers or configs)
    version = None
    if executable:
        result = run([executable, "--version"], timeout=5)
        if result.ok or result.first_line:
            version = result.first_line or None

    if available:
        reason = "LSFG-VK installation detected"
    else:
        reason = (
            "No lsfg-vk executable, library, Vulkan layer manifest, or config was "
            "found. Frame generation is unavailable."
        )
    return LsfgStatus(
        available=available,
        reason=reason,
        version=version,
        executable=executable,
        libraries=libraries,
        layer_names=layers,
        config_paths=configs,
    )


def frame_generation_env(status: LsfgStatus) -> dict[str, str]:
    """Environment to enable the layer, only when a real layer name is known."""
    if not status.available or not status.layer_names:
        return {}
    return {"VK_INSTANCE_LAYERS": ":".join(status.layer_names)}


def status() -> dict:
    return detect_lsfg().to_dict()
