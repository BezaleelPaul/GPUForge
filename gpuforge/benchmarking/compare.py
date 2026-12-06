"""Compare two benchmark results without inventing numbers."""

from __future__ import annotations

import json
from pathlib import Path

from gpuforge.core.util import load_json

_COMPARE_METRICS = (
    "avg_fps",
    "one_percent_low_fps",
    "point_one_percent_low_fps",
    "p99_frametime_ms",
    "frametime_consistency",
    "gpu_load_avg",
    "cpu_load_avg",
)


def load_result(path: str | Path) -> dict:
    payload = load_json(path, default=None)
    if not isinstance(payload, dict):
        raise ValueError(f"cannot read benchmark JSON: {path}")  # noqa: TRY004
    if "result" in payload and isinstance(payload["result"], dict):
        return payload["result"]
    if "metrics" in payload:
        return payload
    raise ValueError(f"not a GPUForge benchmark result: {path}")


def _delta(before: float | None, after: float | None) -> tuple[float | None, float | None]:
    if before is None or after is None:
        return None, None
    absolute = after - before
    percent = (absolute / before * 100.0) if before else None
    return absolute, percent


def score(metrics: dict) -> float | None:
    """Higher is better: average FPS, 1% low, and frame-time stability."""
    avg = metrics.get("avg_fps")
    low = metrics.get("one_percent_low_fps")
    consistency = metrics.get("frametime_consistency")
    if avg is None:
        return None
    avg = float(avg)
    low = float(low) if low is not None else avg * 0.5
    stability = 1.0 / (1.0 + float(consistency)) if consistency is not None else 0.5
    return avg * 0.55 + low * 0.35 + stability * 5.0


def compare(before: dict, after: dict) -> dict:
    metrics_before = before.get("metrics", before)
    metrics_after = after.get("metrics", after)
    rows: list[dict] = []
    for key in _COMPARE_METRICS:
        absolute, percent = _delta(metrics_before.get(key), metrics_after.get(key))
        rows.append(
            {
                "metric": key,
                "before": metrics_before.get(key),
                "after": metrics_after.get(key),
                "delta": absolute,
                "delta_percent": percent,
            }
        )
    score_before = score(metrics_before)
    score_after = score(metrics_after)
    if score_before is not None and score_after is not None:
        winner = "after" if score_after > score_before else "before"
    else:
        winner = "unknown"
    return {
        "before_label": before.get("label", "before"),
        "after_label": after.get("label", "after"),
        "metrics": rows,
        "score_before": score_before,
        "score_after": score_after,
        "winner": winner,
        "disclaimer": (
            "Only average FPS, 1% lows and frame-time stability are scored. "
            "Generated frames are not counted as game-rendered FPS."
        ),
    }


def format_comparison(comparison: dict) -> str:
    lines = [
        f"Before: {comparison['before_label']}",
        f"After : {comparison['after_label']}",
        "",
        f"{'metric':<28}{'before':>10}{'after':>10}{'delta':>10}{'%':>9}",
        "-" * 67,
    ]
    for row in comparison["metrics"]:
        before = row["before"]
        after = row["after"]
        delta = row["delta"]
        percent = row["delta_percent"]
        lines.append(
            f"{row['metric']:<28}"
            f"{(f'{before:.2f}' if isinstance(before, (int, float)) else '-'):>10}"
            f"{(f'{after:.2f}' if isinstance(after, (int, float)) else '-'):>10}"
            f"{(f'{delta:+.2f}' if isinstance(delta, (int, float)) else '-'):>10}"
            f"{(f'{percent:+.1f}%' if isinstance(percent, (int, float)) else '-'):>9}"
        )
    lines.append("")
    lines.append(f"Winner: {comparison['winner']}")
    lines.append(comparison["disclaimer"])
    return "\n".join(lines)


def compare_files(before_path: str | Path, after_path: str | Path) -> dict:
    return compare(load_result(before_path), load_result(after_path))


def export_comparison(comparison: dict, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")
    return target
