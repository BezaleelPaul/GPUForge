"""Thermal and power readings."""

from __future__ import annotations

from gpuforge.core.schema import ThermalInfo
from gpuforge.hardware.detect import detect_thermal


def read() -> ThermalInfo:
    return detect_thermal()


def format_readings(info: ThermalInfo) -> str:
    def value(number: float | None, suffix: str = "") -> str:
        return f"{number}{suffix}" if number is not None else "unavailable"

    lines = [
        f"CPU temperature : {value(info.cpu_temp_c, ' C')}",
        f"GPU temperature : {value(info.gpu_temp_c, ' C')}",
        f"Fan             : {value(info.fan_rpm, ' RPM')}",
        f"Power profile   : {info.power_profile or 'unknown'}",
        f"AC power        : {'connected' if info.ac_online else 'on battery' if info.ac_online is False else 'unknown'}",
        f"Battery         : {value(info.battery_percent, '%')}",
    ]
    if info.warnings:
        lines.append("")
        lines.extend(f"WARNING: {warning}" for warning in info.warnings)
    return "\n".join(lines)
