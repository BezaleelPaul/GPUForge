"""Capability detection and recommendation."""

from gpuforge.capabilities.context import Context
from gpuforge.capabilities.registry import (
    Capability,
    build,
    env_for,
    recommended_ids,
    recommended_profile,
    summary,
)

__all__ = [
    "Capability",
    "Context",
    "build",
    "env_for",
    "recommended_ids",
    "recommended_profile",
    "summary",
]
