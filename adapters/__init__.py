"""Vendor adapter registry."""

from __future__ import annotations

from types import ModuleType

from adapters import amd, generic, intel, nvidia
from adapters.base import OptimizationSpec

_ADAPTERS: dict[str, ModuleType] = {
    "intel": intel.adapter,
    "amd": amd.adapter,
    "nvidia": nvidia.adapter,
    "generic": generic.adapter,
}


def get_adapter(vendor: str) -> ModuleType:
    return _ADAPTERS.get(vendor, generic)


def known_vendors() -> list[str]:
    return ["intel", "amd", "nvidia"]


def all_specs() -> tuple[OptimizationSpec, ...]:
    specs: list[OptimizationSpec] = []
    for vendor in ("intel", "amd", "nvidia", "generic"):
        specs.extend(get_adapter(vendor).SPECS)
    return tuple(specs)


__all__ = [
    "OptimizationSpec",
    "all_specs",
    "amd",
    "generic",
    "get_adapter",
    "intel",
    "known_vendors",
    "nvidia",
]
