"""Inspect and (only with explicit confirmation) clear shader caches."""

from __future__ import annotations

import shutil
from pathlib import Path

from gpuforge.core.schema import CacheInfo
from gpuforge.core.util import human_bytes
from gpuforge.hardware.detect import detect_caches

# Only these directories are considered GPUForge-managed enough to clear.
_CLEARABLE = {
    "mesa": ".cache/mesa_shader_cache",
    "mesa_db": ".cache/mesa_shader_cache_db",
    "vulkan": ".cache/vulkan",
}


class CacheError(RuntimeError):
    pass


def inspect() -> list[CacheInfo]:
    return detect_caches()


def total_size(caches: list[CacheInfo] | None = None) -> int:
    caches = caches if caches is not None else inspect()
    return sum(cache.size_bytes or 0 for cache in caches)


def format_inspection(caches: list[CacheInfo] | None = None) -> str:
    caches = caches if caches is not None else inspect()
    lines = [f"{'cache':<24}{'size':>12}  path", "-" * 78]
    for cache in caches:
        size = human_bytes(cache.size_bytes) if cache.exists else "missing"
        lines.append(f"{cache.name:<24}{size:>12}  {cache.path}")
    lines.append("-" * 78)
    lines.append(f"{'total':<24}{human_bytes(total_size(caches)):>12}")
    lines.append("")
    lines.append("Clearing is optional and never automatic. Steam's shader cache is managed by Steam.")
    return "\n".join(lines)


def clear(which: str = "mesa", confirm: bool = False) -> list[str]:
    if not confirm:
        raise CacheError("refusing to clear caches without explicit confirmation (--yes)")
    if which not in _CLEARABLE:
        raise CacheError(f"refusing to clear {which!r}; choose one of {', '.join(_CLEARABLE)}")
    target = Path.home() / _CLEARABLE[which]
    if not target.exists():
        return []
    removed: list[str] = []
    for child in target.iterdir():
        try:
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child)
            else:
                child.unlink()
            removed.append(str(child))
        except OSError:
            continue
    return removed
