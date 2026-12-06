"""Parse MangoHud CSV logs into honest benchmark results."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from gpuforge.benchmarking.stats import summarize
from gpuforge.core.util import now_iso, safe_float

_HEADER_HINTS = {"fps", "frametime"}


@dataclass
class BenchmarkResult:
    label: str
    source: str
    timestamp: str = field(default_factory=now_iso)
    metrics: dict = field(default_factory=dict)
    environment: dict = field(default_factory=dict)
    columns: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    real_fps: bool = True
    generated_fps: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


def _split_csv_line(line: str) -> list[str]:
    # MangoHud values never contain commas inside quotes in practice; still
    # strip the simple quoting it occasionally emits.
    return [part.strip().strip('"') for part in line.rstrip("\n").split(",")]


def parse_csv_text(text: str, label: str = "", source: str = "") -> BenchmarkResult:
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("empty MangoHud log")

    header_index = None
    columns: list[str] = []
    for index, line in enumerate(lines[:10]):
        candidate = [part.strip().lower() for part in _split_csv_line(line)]
        if _HEADER_HINTS.issubset(set(candidate)):
            header_index = index
            columns = candidate
            break
    if header_index is None:
        raise ValueError("no MangoHud data header (fps,frametime) found")

    environment: dict[str, str] = {}
    if header_index >= 2:
        keys = [key.lower() for key in _split_csv_line(lines[0])]
        values = _split_csv_line(lines[1])
        environment = {
            key: value for key, value in zip(keys, values) if key and value
        }

    rows: list[dict[str, float]] = []
    for line in lines[header_index + 1 :]:
        values = _split_csv_line(line)
        if len(values) < len(columns):
            continue
        row: dict[str, float] = {}
        for key, value in zip(columns, values):
            number = safe_float(value)
            if number is not None:
                row[key] = number
        if "fps" in row:
            rows.append(row)

    if not rows:
        raise ValueError("MangoHud log contains no numeric FPS samples")

    fps = [row["fps"] for row in rows if "fps" in row]
    frametime = [row["frametime"] for row in rows if "frametime" in row]
    extra_keys = [
        "gpu_load",
        "cpu_load",
        "cpu_temp",
        "gpu_temp",
        "gpu_core_clock",
        "ram_used",
        "swap_used",
    ]
    extra = {
        key: [row[key] for row in rows if key in row]
        for key in extra_keys
        if any(key in row for row in rows)
    }
    metrics = summarize(fps, frametime, extra)

    notes: list[str] = []
    if metrics.get("gpu_load_avg") == 0:
        notes.append("GPU load reported as 0 (MangoHud cannot read this sensor on the iGPU).")
    if metrics.get("gpu_temp_avg") == 0:
        notes.append("GPU temperature unavailable on this iGPU.")
    clocks = extra.get("gpu_core_clock") or []
    if clocks and len(set(clocks)) <= 1:
        notes.append(
            "MangoHud reported a constant GPU core clock; its i915 clock probe is "
            "unreliable here. Use intel_gpu_top or /sys/class/drm/card*/gt_cur_freq_mhz."
        )
    if metrics.get("samples", 0) < 30:
        notes.append("Short sample; treat 1% lows as indicative only.")
    return BenchmarkResult(
        label=label or Path(source).stem if source else label or "run",
        source=source,
        metrics=metrics,
        environment=environment,
        columns=columns,
        notes=notes,
    )


def parse_csv_file(path: str | Path, label: str = "") -> BenchmarkResult:
    target = Path(path)
    return parse_csv_text(
        target.read_text(encoding="utf-8", errors="replace"),
        label=label,
        source=str(target),
    )


def find_logs(directory: str | Path) -> list[Path]:
    """Return MangoHud data logs, newest first, excluding summaries."""
    root = Path(directory)
    if not root.exists():
        return []
    logs = [
        path
        for path in root.glob("*.csv")
        if not path.stem.endswith("_summary") and path.is_file()
    ]
    logs.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return logs


def find_summary(directory: str | Path) -> Path | None:
    root = Path(directory)
    if not root.exists():
        return None
    for path in root.glob("*_summary.csv"):
        return path
    return None


def parse_summary_file(path: str | Path) -> dict:
    """Parse MangoHud's summary CSV (header + one data row)."""
    lines = [line for line in Path(path).read_text(encoding="utf-8").splitlines() if line]
    if len(lines) < 2:
        return {}
    headers = _split_csv_line(lines[0])
    values = _split_csv_line(lines[1])
    return {
        headers[index]: values[index]
        for index in range(min(len(headers), len(values)))
    }


def find_result_files(directory: str | Path) -> list[Path]:
    root = Path(directory)
    if not root.exists():
        return []
    return sorted(root.glob("result-*.json"))


def slug_for_label(label: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-") or "run"
