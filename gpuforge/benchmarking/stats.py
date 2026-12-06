"""Frame-time and FPS statistics."""

from __future__ import annotations

import math
from collections.abc import Iterable


def mean(values: Iterable[float]) -> float | None:
    items = [float(v) for v in values if v is not None]
    return sum(items) / len(items) if items else None


def stdev(values: Iterable[float]) -> float | None:
    items = [float(v) for v in values if v is not None]
    if len(items) < 2:
        return 0.0 if items else None
    average = sum(items) / len(items)
    variance = sum((item - average) ** 2 for item in items) / (len(items) - 1)
    return math.sqrt(variance)


def percentile(values: Iterable[float], pct: float) -> float | None:
    items = sorted(float(v) for v in values if v is not None)
    if not items:
        return None
    pct = max(0.0, min(100.0, float(pct)))
    if len(items) == 1:
        return items[0]
    rank = (pct / 100.0) * (len(items) - 1)
    lower = math.floor(rank)
    upper = math.ceil(rank)
    if lower == upper:
        return items[int(rank)]
    weight = rank - lower
    return items[lower] * (1.0 - weight) + items[upper] * weight


def low_fps(values: Iterable[float], fraction: float) -> float | None:
    """Worst ``fraction`` of frames, averaged (e.g. 0.01 for 1% low)."""
    items = sorted(float(v) for v in values if v is not None)
    if not items:
        return None
    count = max(1, round(len(items) * fraction))
    worst = items[:count]
    return sum(worst) / len(worst)


def summarize(
    fps: Iterable[float],
    frametime_ms: Iterable[float] | None = None,
    extra: dict[str, Iterable[float]] | None = None,
) -> dict:
    fps_values = [float(v) for v in fps if v is not None]
    frametime_values = [float(v) for v in (frametime_ms or []) if v is not None]
    metrics: dict[str, float | int | None] = {
        "samples": len(fps_values),
        "avg_fps": mean(fps_values),
        "min_fps": min(fps_values) if fps_values else None,
        "max_fps": max(fps_values) if fps_values else None,
        "one_percent_low_fps": low_fps(fps_values, 0.01),
        "point_one_percent_low_fps": low_fps(fps_values, 0.001),
        "p99_fps": percentile(fps_values, 1.0),
        "avg_frametime_ms": mean(frametime_values),
        "p99_frametime_ms": percentile(frametime_values, 99.0),
        "frametime_stdev_ms": stdev(frametime_values),
    }
    if metrics["avg_frametime_ms"] and metrics["frametime_stdev_ms"] is not None:
        metrics["frametime_consistency"] = metrics["frametime_stdev_ms"] / metrics[
            "avg_frametime_ms"
        ]
    for key, values in (extra or {}).items():
        metrics[f"{key}_avg"] = mean(values)
        metrics[f"{key}_max"] = max((float(v) for v in values if v is not None), default=None)
    return metrics
