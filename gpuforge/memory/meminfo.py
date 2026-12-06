"""Read-only memory, zram and pressure diagnostics."""

from __future__ import annotations

from pathlib import Path

from gpuforge.core.util import human_mb, read_text, safe_int


def _meminfo() -> dict[str, int]:
    values: dict[str, int] = {}
    for line in read_text("/proc/meminfo").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].isdigit():
            values[parts[0].rstrip(":")] = int(parts[1]) // 1024
    return values


def zram() -> list[dict]:
    devices: list[dict] = []
    for base in sorted(Path("/sys/block").glob("zram*")):
        disksize = safe_int(read_text(base / "disksize").strip()) or 0
        mem_used = safe_int(read_text(base / "mem_used_total").strip()) or 0
        data = safe_int(read_text(base / "stat").split()[0]) if (base / "stat").exists() else None
        devices.append(
            {
                "name": base.name,
                "disksize_bytes": disksize,
                "mem_used_bytes": mem_used,
                "data_bytes": data,
            }
        )
    return devices


def pressure() -> dict:
    result: dict[str, dict[str, float]] = {}
    for line in read_text("/proc/pressure/memory").splitlines():
        parts = line.split()
        if not parts:
            continue
        kind = parts[0]
        values: dict[str, float] = {}
        for part in parts[1:]:
            if "=" not in part:
                continue
            key, raw = part.split("=", 1)
            try:
                values[key] = float(raw)
            except ValueError:
                continue
        result[kind] = values
    return result


def read() -> dict:
    mem = _meminfo()
    total = mem.get("MemTotal")
    available = mem.get("MemAvailable")
    swap_total = mem.get("SwapTotal")
    swap_free = mem.get("SwapFree")
    used_percent = (
        (total - available) / total * 100.0 if total and available is not None else None
    )
    swap_used_percent = (
        (swap_total - swap_free) / swap_total * 100.0
        if swap_total and swap_free is not None
        else None
    )
    return {
        "ram_total_mb": total,
        "ram_available_mb": available,
        "ram_used_percent": round(used_percent, 1) if used_percent is not None else None,
        "swap_total_mb": swap_total,
        "swap_free_mb": swap_free,
        "swap_used_percent": round(swap_used_percent, 1)
        if swap_used_percent is not None
        else None,
        "zram": zram(),
        "pressure": pressure(),
    }


def recommendations(data: dict | None = None) -> list[str]:
    data = data or read()
    notes: list[str] = []
    used = data.get("ram_used_percent")
    if used is not None and used >= 90:
        notes.append("RAM is over 90% used; background apps will cause stutter or OOM kills.")
    swap_used = data.get("swap_used_percent")
    if swap_used is not None and swap_used >= 60 and not data.get("zram"):
        notes.append("Disk swap is heavily used; consider zram-tools for compressed RAM swap.")
    if not data.get("zram"):
        notes.append("No zram device found; `apt install zram-tools` can reduce swapping stalls.")
    pressure_values = data.get("pressure", {}).get("some", {})
    if pressure_values.get("avg10", 0) >= 10:
        notes.append(
            f"Memory pressure is high (some avg10={pressure_values['avg10']:.1f}%); "
            "close heavy background apps before gaming."
        )
    if not notes:
        notes.append("Memory pressure looks healthy for gaming.")
    return notes


def format_readings(data: dict) -> str:
    lines = [
        (
            f"RAM  : {human_mb(data.get('ram_available_mb'))} available / "
            f"{human_mb(data.get('ram_total_mb'))} total "
            f"({data.get('ram_used_percent')}% used)"
        ),
        (
            f"Swap : {human_mb(data.get('swap_free_mb'))} free / "
            f"{human_mb(data.get('swap_total_mb'))} total"
        ),
    ]
    for device in data.get("zram", []):
        lines.append(
            f"zram : {device['name']} size={human_mb(device['disksize_bytes'] / 1048576)} "
            f"resident={human_mb(device['mem_used_bytes'] / 1048576)}"
        )
    lines.append("")
    lines.extend(f"- {note}" for note in recommendations(data))
    return "\n".join(lines)
