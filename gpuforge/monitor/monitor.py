"""Live system/GPU monitor using only read-only interfaces."""

from __future__ import annotations

import json
import time
from pathlib import Path

from gpuforge.core.util import read_text, safe_float, safe_int
from gpuforge.hardware.detect import detect_thermal


def _meminfo() -> dict[str, int]:
    values: dict[str, int] = {}
    for line in read_text("/proc/meminfo").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].isdigit():
            values[parts[0].rstrip(":")] = int(parts[1]) // 1024
    return values


def _cpu_freq_mhz() -> list[int]:
    freqs: list[int] = []
    for path in sorted(Path("/sys/devices/system/cpu").glob("cpu[0-9]*/cpufreq/scaling_cur_freq")):
        value = safe_int(read_text(path).strip())
        if value:
            freqs.append(value // 1000)
    return freqs


def _gpu_freq_mhz() -> int | None:
    for path in sorted(Path("/sys/class/drm").glob("card[0-9]*/gt_cur_freq_mhz")):
        value = safe_int(read_text(path).strip())
        if value:
            return value
    return None


def _zram() -> dict[str, int]:
    total = 0
    used = 0
    for base in Path("/sys/block").glob("zram*"):
        disksize = safe_int(read_text(base / "disksize").strip()) or 0
        mem_used = safe_int(read_text(base / "mem_used_total").strip()) or 0
        total += disksize
        used += mem_used
    return {"total_bytes": total, "used_bytes": used}


def sample() -> dict:
    mem = _meminfo()
    load = read_text("/proc/loadavg").split()
    thermal = detect_thermal()
    return {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "load_1m": safe_float(load[0]) if load else None,
        "load_5m": safe_float(load[1]) if len(load) > 1 else None,
        "cpu_freq_mhz": _cpu_freq_mhz(),
        "cpu_temp_c": thermal.cpu_temp_c,
        "gpu_temp_c": thermal.gpu_temp_c,
        "gpu_freq_mhz": _gpu_freq_mhz(),
        "ram_total_mb": mem.get("MemTotal"),
        "ram_available_mb": mem.get("MemAvailable"),
        "swap_total_mb": mem.get("SwapTotal"),
        "swap_free_mb": mem.get("SwapFree"),
        "zram": _zram(),
        "power_profile": thermal.power_profile,
        "ac_online": thermal.ac_online,
        "battery_percent": thermal.battery_percent,
        "warnings": thermal.warnings,
    }


def format_sample(data: dict) -> str:
    freqs = data.get("cpu_freq_mhz") or []
    freq_text = f"{min(freqs)}-{max(freqs)} MHz" if freqs else "n/a"
    return (
        f"{data['timestamp']}  load={data.get('load_1m')}  cpu={freq_text}  "
        f"temp={data.get('cpu_temp_c') or '?'}C  gpu={data.get('gpu_freq_mhz') or '?'}MHz  "
        f"ram={data.get('ram_available_mb')}/{data.get('ram_total_mb')}MiB free  "
        f"swap_free={data.get('swap_free_mb')}MiB"
    )


def run(interval: float = 1.0, duration: float | None = None, as_json: bool = False) -> int:
    if interval < 0.2:
        raise ValueError("interval must be at least 0.2 seconds")
    start = time.monotonic()
    try:
        while True:
            data = sample()
            print(json.dumps(data) if as_json else format_sample(data), flush=True)
            if duration is not None and time.monotonic() - start >= duration:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        return 130
    return 0
