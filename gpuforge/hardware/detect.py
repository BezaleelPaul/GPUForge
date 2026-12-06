"""Hardware and capability detection.

All detectors are read-only and tolerate missing tools.  Parsing functions are
kept pure so they can be unit tested against captured fixture text without the
corresponding hardware being present.
"""

from __future__ import annotations

import json
import os
import platform
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from gpuforge.core.schema import (
    CacheInfo,
    DetectionReport,
    DisplayInfo,
    DisplayOutput,
    GpuInfo,
    SystemInfo,
    ThermalInfo,
    ToolInfo,
)
from gpuforge.core.util import now_iso, read_text, run, safe_float, safe_int

VENDOR_IDS = {
    "8086": "intel",
    "1002": "amd",
    "10de": "nvidia",
    "1af4": "virtio",
    "15ad": "vmware",
    "1b36": "redhat",
    "1414": "microsoft",
}

VENDOR_NAMES = {
    "intel": "Intel",
    "amd": "AMD",
    "nvidia": "NVIDIA",
    "virtio": "Virtio",
    "vmware": "VMware",
    "redhat": "Red Hat",
    "microsoft": "Microsoft",
    "unknown": "Unknown",
}

# PCI display classes: VGA, 3D controller, other display controller
_DISPLAY_CLASSES = {"0300", "0302", "0380"}
_LSPCI_RE = re.compile(
    r"^(?P<slot>[0-9a-fA-F:.\-]+)\s+.*?\[(?P<cls>0300|0302|0380)\]:\s*"
    r"(?P<name>.*?)\s*\[(?P<vid>[0-9a-fA-F]{4}):(?P<did>[0-9a-fA-F]{4})\](?:\s*\(rev.*\))?\s*$"
)


# ---------------------------------------------------------------------------
# Pure parsers (unit-testable)
# ---------------------------------------------------------------------------


def parse_lspci(text: str) -> list[dict[str, str]]:
    """Parse ``lspci -Dnnk`` output into display-controller records.

    ``lspci`` does not separate devices with blank lines; each device starts
    with an unindented PCI slot line and is followed by tab-indented detail
    lines.  We therefore group on the unindented slot line.
    """
    blocks: list[list[str]] = []
    current: list[str] = []
    for line in text.splitlines():
        if line and not line[0].isspace() and re.match(r"^[0-9a-fA-F:.\-]+\s", line):
            if current:
                blocks.append(current)
            current = [line]
        elif current:
            current.append(line)
    if current:
        blocks.append(current)

    devices: list[dict[str, str]] = []
    for lines in blocks:
        match = _LSPCI_RE.match(lines[0].strip())
        if not match:
            continue
        driver = ""
        for line in lines[1:]:
            if "Kernel driver in use:" in line:
                driver = line.split("Kernel driver in use:", 1)[1].strip()
                break
        name = re.sub(r"\s*\(rev\s+[0-9a-fA-F]+\)\s*$", "", match.group("name")).strip()
        vid = match.group("vid").lower()
        devices.append(
            {
                "slot": match.group("slot"),
                "pci_id": f"{vid}:{match.group('did').lower()}",
                "vendor_id": vid,
                "device_id": match.group("did").lower(),
                "vendor": VENDOR_IDS.get(vid, "unknown"),
                "name": name,
                "driver": driver,
                "class": match.group("cls"),
            }
        )
    return devices


def parse_glxinfo(text: str) -> dict[str, Any]:
    """Parse the useful subset of ``glxinfo -B``."""
    info: dict[str, Any] = {}
    patterns = {
        "vendor": r"OpenGL vendor string:\s*(.+)",
        "renderer": r"OpenGL renderer string:\s*(.+)",
        "version": r"OpenGL version string:\s*(.+)",
        "core_version": r"OpenGL core profile version string:\s*(.+)",
        "glsl": r"OpenGL core profile shading language version string:\s*(.+)",
        "video_memory_mb": r"Video memory:\s*(\d+)\s*MB",
        "unified_memory": r"Unified memory:\s*(yes|no)",
        "max_core": r"Max core profile version:\s*(.+)",
        "direct_rendering": r"direct rendering:\s*(yes|no)",
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            value: Any = match.group(1).strip()
            if key == "video_memory_mb":
                value = safe_int(value)
            elif key == "unified_memory" or key == "direct_rendering":
                value = value.lower() == "yes"
            info[key] = value
    return info


def parse_vulkan_summary(text: str) -> list[dict[str, Any]]:
    """Parse ``vulkaninfo --summary`` GPU blocks."""
    devices: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for raw in text.splitlines():
        line = raw.rstrip()
        match = re.match(r"^GPU(\d+):\s*$", line)
        if match:
            if current is not None:
                devices.append(current)
            current = {"index": int(match.group(1))}
            continue
        if current is None:
            continue
        item = re.match(r"^\s*([A-Za-z][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$", line)
        if item:
            key = item.group(1)
            value = item.group(2).strip()
            normalized = {
                "apiVersion": "api_version",
                "driverVersion": "driver_version",
                "vendorID": "vendor_id",
                "deviceID": "device_id",
                "deviceType": "device_type",
                "deviceName": "name",
                "driverID": "driver_id",
                "driverName": "driver_name",
                "driverInfo": "driver_info",
                "conformanceVersion": "conformance_version",
            }.get(key, key.lower())
            current[normalized] = value
    if current is not None:
        devices.append(current)
    return devices


def vulkan_device_is_gpu(device: dict[str, Any]) -> bool:
    device_type = str(device.get("device_type", "")).upper()
    return "GPU" in device_type and "CPU" not in device_type and "OTHER" not in device_type


def parse_vulkan_layers(text: str) -> list[str]:
    """Extract Vulkan layer names from full or summary ``vulkaninfo`` output.

    ``vulkaninfo --summary`` prints ``Instance Layers:`` while the full dump
    prints ``Layers:``; both are accepted.
    """
    layers: list[str] = []
    in_layers = False
    for line in text.splitlines():
        if re.match(r"^(Instance )?Layers:\s*count\s*=", line):
            in_layers = True
            continue
        if in_layers:
            if line.startswith(("Devices:", "Instance Extensions:")):
                in_layers = False
                continue
            match = re.match(r"^\s*(VK_LAYER_[A-Za-z0-9_]+)\b", line)
            if match:
                layers.append(match.group(1))
    return sorted(set(layers))


def parse_vulkan_device_extensions(text: str) -> dict[int, list[str]]:
    """Extract per-GPU device extensions from full ``vulkaninfo`` output."""
    result: dict[int, list[str]] = {}
    parts = re.split(r"(?m)^GPU(\d+):\s*$", text)
    for index in range(1, len(parts), 2):
        gpu_index = int(parts[index])
        body = parts[index + 1] if index + 1 < len(parts) else ""
        ext_block = re.search(
            r"Device Extensions:\s*count\s*=\s*\d+\s*\n(?P<body>(?:\s+VK_\S+.*\n)+)",
            body,
        )
        if not ext_block:
            continue
        extensions = re.findall(r"^\s+(VK_[A-Za-z0-9_]+)\b", ext_block.group("body"), re.MULTILINE)
        if extensions:
            result[gpu_index] = extensions
    return result


def parse_xrandr(text: str) -> DisplayInfo:
    """Parse ``xrandr --current`` into a DisplayInfo."""
    outputs: list[DisplayOutput] = []
    lines = text.splitlines()
    current: DisplayOutput | None = None
    for line in lines[1:]:
        connected = re.match(
            r"^(?P<name>\S+)\s+connected(?:\s+(?P<primary>primary))?\s+"
            r"(?P<w>\d+)x(?P<h>\d+)\+(?P<x>\d+)\+(?P<y>\d+)",
            line,
        )
        if connected:
            current = DisplayOutput(
                name=connected.group("name"),
                connected=True,
                width=safe_int(connected.group("w")),
                height=safe_int(connected.group("h")),
                primary=bool(connected.group("primary")),
            )
            outputs.append(current)
            continue
        disconnected = re.match(r"^(?P<name>\S+)\s+disconnected\b", line)
        if disconnected:
            outputs.append(DisplayOutput(name=disconnected.group("name"), connected=False))
            current = None
            continue
        mode = re.match(r"^\s+(?P<w>\d+)x(?P<h>\d+)\s+(?P<rate>[\d.]+)(?P<star>\*)?", line)
        if mode and current is not None and mode.group("star"):
            current.refresh_hz = safe_float(mode.group("rate"))
    primary = next((item for item in outputs if item.primary and item.connected), None)
    primary = primary or next((item for item in outputs if item.connected), None)
    if primary:
        return DisplayInfo(
            outputs=outputs,
            width=primary.width,
            height=primary.height,
            refresh_hz=primary.refresh_hz,
        )
    return DisplayInfo(outputs=outputs)


def parse_meminfo(text: str) -> dict[str, int]:
    values: dict[str, int] = {}
    for line in text.splitlines():
        match = re.match(r"^(\w+):\s+(\d+)\s*kB", line)
        if match:
            values[match.group(1)] = int(match.group(2)) // 1024
    return values


# ---------------------------------------------------------------------------
# Live detectors
# ---------------------------------------------------------------------------


def _read_power_profile() -> str:
    for path in (
        "/sys/firmware/acpi/platform_profile",
        "/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor",
    ):
        value = read_text(path).strip()
        if value:
            return value
    result = run(["powerprofilesctl", "get"], timeout=3)
    return result.first_line if result.ok else ""


def _read_ac_online() -> bool | None:
    for base in Path("/sys/class/power_supply").glob("*"):
        kind = read_text(base / "type").strip().lower()
        if kind in {"mains", "usb"}:
            online = read_text(base / "online").strip()
            if online in {"0", "1"}:
                return online == "1"
    return None


def _read_battery_percent() -> int | None:
    for base in Path("/sys/class/power_supply").glob("BAT*"):
        capacity = safe_int(read_text(base / "capacity").strip())
        if capacity is not None:
            return capacity
    return None


def detect_system() -> SystemInfo:
    cpu_text = read_text("/proc/cpuinfo")
    model = "unknown"
    model_match = re.search(r"^model name\s*:\s*(.+)$", cpu_text, re.MULTILINE)
    if model_match:
        model = model_match.group(1).strip()
    logical = cpu_text.count("processor\t:") or len(
        re.findall(r"^processor\s*:", cpu_text, re.MULTILINE)
    )
    pairs: set[tuple[str, str]] = set()
    phys_id = core_id = None
    for line in cpu_text.splitlines():
        if line.startswith("physical id"):
            phys_id = line.split(":", 1)[1].strip()
        elif line.startswith("core id"):
            core_id = line.split(":", 1)[1].strip()
        elif not line.strip() and phys_id is not None and core_id is not None:
            pairs.add((phys_id, core_id))
            phys_id = core_id = None
    if phys_id is not None and core_id is not None:
        pairs.add((phys_id, core_id))
    if not pairs:
        m_cores = re.search(r"^cpu cores\s*:\s*(\d+)", cpu_text, re.MULTILINE)
        m_phys = re.search(r"^physical id\s*:\s*(\d+)", cpu_text, re.MULTILINE)
        cores_per_socket = safe_int(m_cores.group(1)) if m_cores else None
        sockets = safe_int(m_phys.group(1)) if m_phys else None
        if cores_per_socket and sockets is not None:
            physical = cores_per_socket * (sockets + 1)
        else:
            physical = cores_per_socket
    else:
        physical = len(pairs)

    meminfo = parse_meminfo(read_text("/proc/meminfo"))
    distro = ""
    os_release = read_text("/etc/os-release")
    distro_match = re.search(r'^PRETTY_NAME="?(.+?)"?$', os_release, re.MULTILINE)
    if distro_match:
        distro = distro_match.group(1)

    return SystemInfo(
        cpu_model=model,
        physical_cores=physical,
        logical_cores=logical or None,
        ram_total_mb=meminfo.get("MemTotal"),
        ram_available_mb=meminfo.get("MemAvailable"),
        swap_total_mb=meminfo.get("SwapTotal"),
        kernel=platform.release(),
        distro=distro,
        desktop=os.environ.get("XDG_CURRENT_DESKTOP", ""),
        session_type=os.environ.get("XDG_SESSION_TYPE", ""),
        power_profile=_read_power_profile(),
        ac_online=_read_ac_online(),
        battery_percent=_read_battery_percent(),
    )


def _render_node_for_slot(slot: str) -> str | None:
    """Map a PCI slot to its DRM render node via /sys/class/drm."""
    for node in sorted(Path("/sys/class/drm").glob("renderD*")):
        device_link = node / "device"
        try:
            target = str(device_link.resolve())
        except OSError:
            continue
        if slot in target:
            return f"/dev/dri/{node.name}"
    return None


def _gpu_frequency(slot: str) -> dict[str, int]:
    """Read i915/amdgpu frequency limits and the live clock, if exposed."""
    for card in sorted(Path("/sys/class/drm").glob("card[0-9]*")):
        try:
            target = str((card / "device").resolve())
        except OSError:
            continue
        if slot not in target:
            continue
        mapping = {
            "cur": "gt_cur_freq_mhz",
            "min": "gt_min_freq_mhz",
            "max": "gt_max_freq_mhz",
            "boost": "gt_boost_freq_mhz",
            "rp0": "gt_RP0_freq_mhz",
            "rp1": "gt_RP1_freq_mhz",
            "rpn": "gt_RPn_freq_mhz",
        }
        frequency: dict[str, int] = {}
        for key, filename in mapping.items():
            value = safe_int(read_text(card / filename).strip())
            if value is not None:
                frequency[key] = value
        actual = safe_int(read_text(card / "gt/gt0/rps_act_freq_mhz").strip())
        if actual is not None:
            frequency["act"] = actual
        # AMD exposes different files; keep the generic ones if present.
        for key, filename in (
            ("cur", "pp_dpm_sclk"),
        ):
            if key in frequency:
                continue
            text = read_text(card / "device" / filename).strip()
            match = re.search(r"(\d+)Mhz\s*\*", text, re.IGNORECASE)
            if match:
                frequency[key] = int(match.group(1))
        return frequency
    return {}


@lru_cache(maxsize=1)
def _vulkan_summary_text() -> str:
    return run(["vulkaninfo", "--summary"], timeout=15).stdout


@lru_cache(maxsize=1)
def _vulkan_full_text() -> str:
    return run(["vulkaninfo"], timeout=25).stdout


def _nvidia_vram_mb() -> int | None:
    result = run(
        ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
        timeout=5,
    )
    if not result.ok:
        return None
    return safe_int(result.first_line)


def _amd_vram_mb(slot: str) -> int | None:
    base = Path(f"/sys/bus/pci/devices/{slot}")
    total = read_text(base / "mem_info_vram_total").strip()
    if total.isdigit():
        return int(total) // (1024 * 1024)
    return None


def _integrated_hint(vendor: str, name: str, vram_mb: int | None, glx: dict[str, Any]) -> bool | None:
    if vendor == "intel":
        return True
    if vendor == "nvidia":
        return False
    if vendor == "amd":
        lowered = name.lower()
        integrated_markers = (
            "renoir",
            "cezanne",
            "rembrandt",
            "phoenix",
            "lucienne",
            "raderon graphics",
            "radeon graphics",
            "vega",
            "mendocino",
        )
        discrete_markers = ("navi", "rx ", "polaris", "vega 56", "vega 64", "r9 ", "r7 ")
        if any(marker in lowered for marker in discrete_markers):
            return False
        if any(marker in lowered for marker in integrated_markers):
            return True
        return None
    if glx.get("unified_memory") is True:
        return True
    return None


def detect_gpus(report: DetectionReport | None = None) -> list[GpuInfo]:
    lspci_text = run(["lspci", "-Dnnk"], timeout=5).stdout
    devices = parse_lspci(lspci_text)
    glx = parse_glxinfo(run(["glxinfo", "-B"], timeout=8).stdout)
    vulkan_devices = parse_vulkan_summary(_vulkan_summary_text())
    vulkan_ext = parse_vulkan_device_extensions(_vulkan_full_text())

    gpus: list[GpuInfo] = []
    for device in devices:
        vendor = device["vendor"]
        glx_for_device = glx if not gpus else {}
        vram: int | None = None
        shared = False
        if vendor == "intel" and glx_for_device.get("video_memory_mb"):
            vram = glx_for_device["video_memory_mb"]
            shared = bool(glx_for_device.get("unified_memory"))
        elif vendor == "amd":
            vram = _amd_vram_mb(device["slot"])
        elif vendor == "nvidia":
            vram = _nvidia_vram_mb()

        vulkan_match = None
        for candidate in vulkan_devices:
            if str(candidate.get("vendor_id", "")).lower().endswith(device["vendor_id"]) and str(
                candidate.get("device_id", "")
            ).lower().endswith(device["device_id"]):
                vulkan_match = candidate
                break
        vulkan_index = vulkan_match.get("index") if vulkan_match else None
        extensions = vulkan_ext.get(vulkan_index, []) if vulkan_index is not None else []

        gpus.append(
            GpuInfo(
                vendor=vendor,
                name=device["name"],
                pci_id=device["pci_id"],
                driver=device["driver"],
                integrated=_integrated_hint(vendor, device["name"], vram, glx_for_device),
                vram_mb=vram,
                shared_memory=shared,
                render_node=_render_node_for_slot(device["slot"]),
                frequency=_gpu_frequency(device["slot"]),
                opengl=glx_for_device if not gpus else {},
                vulkan=vulkan_match or {},
                extensions=extensions,
            )
        )
    return gpus


def detect_display() -> DisplayInfo:
    xrandr = run(["xrandr", "--current"], timeout=5)
    if xrandr.ok and xrandr.stdout.strip():
        info = parse_xrandr(xrandr.stdout)
        info.compositor = os.environ.get("XDG_CURRENT_DESKTOP", "")
        if not info.width:
            _display_from_sysfs(info)
        return info
    info = DisplayInfo(compositor=os.environ.get("XDG_CURRENT_DESKTOP", ""))
    _display_from_sysfs(info)
    return info


def _display_from_sysfs(info: DisplayInfo) -> None:
    for status_path in sorted(Path("/sys/class/drm").glob("card*-*/status")):
        if read_text(status_path).strip() != "connected":
            continue
        modes_path = status_path.parent / "modes"
        modes = read_text(modes_path).splitlines()
        name = status_path.parent.name
        if modes:
            match = re.match(r"(\d+)x(\d+)", modes[0].strip())
            if match:
                output = DisplayOutput(
                    name=name,
                    connected=True,
                    width=int(match.group(1)),
                    height=int(match.group(2)),
                )
                info.outputs.append(output)
                if info.width is None:
                    info.width, info.height = output.width, output.height


_PACKAGE_FOR_TOOL = {
    "vulkaninfo": "vulkan-tools",
    "glxinfo": "mesa-utils",
    "eglinfo": "mesa-utils",
    "mangohud": "mangohud",
    "gamemoderun": "gamemode",
    "gamescope": "gamescope",
    "steam": "steam-installer",
    "intel_gpu_top": "intel-gpu-tools",
    "sensors": "lm-sensors",
    "inxi": "inxi",
    "vkcube": "vulkan-tools",
    "powerprofilesctl": "power-profiles-daemon",
}


def _dpkg_version(package: str) -> str | None:
    result = run(["dpkg-query", "-W", "-f=${Version}", package], timeout=4)
    version = result.stdout.strip()
    return version or None if result.ok else None


def _tool_version(name: str, path: str) -> str | None:
    commands = {
        "mangohud": [path, "--version"],
        "gamescope": [path, "--version"],
        "sensors": [path, "-v"],
    }
    command = commands.get(name)
    if not command:
        return None
    result = run(command, timeout=5)
    text = (result.stdout or result.stderr).strip().splitlines()
    return text[0].strip() if text else None


def detect_tools() -> dict[str, ToolInfo]:
    names = [
        "vulkaninfo",
        "glxinfo",
        "eglinfo",
        "mangohud",
        "gamemoderun",
        "gamescope",
        "steam",
        "intel_gpu_top",
        "nvidia-smi",
        "sensors",
        "inxi",
        "vkcube",
        "lsfg-vk",
        "powerprofilesctl",
    ]
    from shutil import which

    tools: dict[str, ToolInfo] = {}
    for name in names:
        path = None
        for candidate in (name, f"/usr/games/{name}"):
            path = which(candidate)
            if path:
                break
        package = _PACKAGE_FOR_TOOL.get(name)
        version = _dpkg_version(package) if (package and path) else None
        if version is None and path:
            version = _tool_version(name, path)
        tools[name] = ToolInfo(name=name, available=bool(path), path=path, version=version)
    return tools


def detect_thermal(system: SystemInfo | None = None) -> ThermalInfo:
    system = system or detect_system()
    info = ThermalInfo(
        ac_online=system.ac_online,
        battery_percent=system.battery_percent,
        power_profile=system.power_profile,
    )
    result = run(["sensors", "-j"], timeout=5)
    payload: dict[str, Any] = {}
    if result.ok and result.stdout.strip():
        try:
            payload = json.loads(result.stdout)
        except json.JSONDecodeError:
            payload = {}

    cpu_temps: list[float] = []
    gpu_temps: list[float] = []
    fan: int | None = None
    for chip, values in payload.items():
        if not isinstance(values, dict):
            continue
        chip_lower = chip.lower()
        for key, readings in values.items():
            if not isinstance(readings, dict):
                continue
            for reading_name, raw in readings.items():
                if not isinstance(raw, (int, float)):
                    continue
                value = float(raw)
                if reading_name.endswith("_input") and "temp" in reading_name:
                    if "gpu" in chip_lower or "i915" in chip_lower:
                        gpu_temps.append(value)
                    elif (
                        "coretemp" in chip_lower or "k10temp" in chip_lower or "cpu" in chip_lower
                    ) and (
                        "package" in key.lower()
                        or "tctl" in key.lower()
                        or "cpu" in key.lower()
                    ):
                        cpu_temps.append(value)
                if reading_name == "fan1_input":
                    fan = int(value)
    info.cpu_temp_c = max(cpu_temps) if cpu_temps else _sysfs_temp("x86_pkg_temp")
    info.gpu_temp_c = max(gpu_temps) if gpu_temps else None
    info.fan_rpm = fan if fan is not None else _sysfs_fan()

    if info.cpu_temp_c is not None:
        if info.cpu_temp_c >= 95:
            info.warnings.append(f"CPU is critically hot ({info.cpu_temp_c:.0f} C). Stop and cool down.")
        elif info.cpu_temp_c >= 85:
            info.warnings.append(f"CPU is hot ({info.cpu_temp_c:.0f} C); expect thermal throttling.")
    if info.ac_online is False:
        info.warnings.append("Running on battery: performance is usually reduced. Plug in AC power.")
    if info.battery_percent is not None and info.battery_percent < 20 and info.ac_online is False:
        info.warnings.append(f"Battery low ({info.battery_percent}%).")
    return info


def _sysfs_temp(zone_type: str) -> float | None:
    for zone in sorted(Path("/sys/class/thermal").glob("thermal_zone*")):
        if read_text(zone / "type").strip() == zone_type:
            value = safe_float(read_text(zone / "temp").strip())
            if value is not None:
                return value / 1000.0
    return None


def _sysfs_fan() -> int | None:
    for path in sorted(Path("/sys/class/hwmon").glob("hwmon*/fan1_input")):
        value = safe_int(read_text(path).strip())
        if value is not None:
            return value
    return None


def detect_caches() -> list[CacheInfo]:
    candidates = [
        ("Mesa GL shader cache", Path.home() / ".cache" / "mesa_shader_cache"),
        ("Mesa shader cache DB", Path.home() / ".cache" / "mesa_shader_cache_db"),
        ("Mesa Vulkan cache", Path.home() / ".cache" / "vulkan"),
        ("NVIDIA cache", Path.home() / ".cache" / "nvidia"),
        ("Steam shader cache", Path.home() / ".local/share/Steam/steamapps/shadercache"),
    ]
    caches: list[CacheInfo] = []
    for name, path in candidates:
        exists = path.exists()
        size = None
        if exists:
            result = run(["du", "-sk", str(path)], timeout=10)
            if result.ok:
                size = safe_int(result.first_line.split()[0])
                size = size * 1024 if size is not None else None
        caches.append(CacheInfo(name=name, path=str(path), size_bytes=size, exists=exists))
    return caches


def detect_all(include_slow: bool = True) -> DetectionReport:
    system = detect_system()
    gpus = detect_gpus()
    vulkan_full = _vulkan_full_text() if include_slow else ""
    report = DetectionReport(
        timestamp=now_iso(),
        system=system,
        gpus=gpus,
        display=detect_display(),
        tools=detect_tools(),
        vulkan_layers=parse_vulkan_layers(vulkan_full),
        thermal=detect_thermal(system),
        caches=detect_caches() if include_slow else [],
    )
    if not report.gpus:
        report.notes.append("No PCI display controller detected; falling back to generic mode.")
    elif report.primary_gpu and report.primary_gpu.vendor == "unknown":
        report.notes.append("Unknown GPU vendor; only generic optimisations will be offered.")
    for tool_name in ("vulkaninfo", "glxinfo", "mangohud", "gamemoderun"):
        if not report.tool(tool_name).available:
            report.notes.append(f"Optional tool missing: {tool_name}")
    if not report.tool("gamescope").available:
        report.notes.append("Gamescope is not installed; resolution upscaling via Gamescope is unavailable.")
    return report
