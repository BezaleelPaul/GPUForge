from __future__ import annotations

from gpuforge.hardware.detect import (
    parse_glxinfo,
    parse_lspci,
    parse_meminfo,
    parse_vulkan_device_extensions,
    parse_vulkan_layers,
    parse_vulkan_summary,
    parse_xrandr,
)

LSPCI = """\
0000:00:00.0 Host bridge [0600]: Intel Corporation Host Bridge [8086:5904] (rev 02)
\tKernel driver in use: skl_uncore
0000:00:02.0 VGA compatible controller [0300]: Intel Corporation Kaby Lake-U GT2 [HD Graphics 620] [8086:5916] (rev 02)
\tSubsystem: Dell Device [1028:07a7]
\tKernel driver in use: i915
\tKernel modules: i915
0000:01:00.0 3D controller [0302]: NVIDIA Corporation GM108M [GeForce 930MX] [10de:134e] (rev a2)
\tKernel driver in use: nvidia
"""

GLX = """\
name of display: :0
display: :0  screen: 0
direct rendering: Yes
Extended renderer info (GLX_MESA_query_renderer):
    Vendor: Intel (0x8086)
    Device: Mesa Intel(R) HD Graphics 620 (KBL GT2) (0x5916)
    Version: 26.0.8
    Accelerated: yes
    Video memory: 7816MB
    Unified memory: yes
    Preferred profile: core (0x1)
    Max core profile version: 4.6
OpenGL vendor string: Intel
OpenGL renderer string: Mesa Intel(R) HD Graphics 620 (KBL GT2)
OpenGL core profile version string: 4.6 (Core Profile) Mesa 26.0.8
OpenGL version string: 4.6 (Compatibility Profile) Mesa 26.0.8
OpenGL core profile shading language version string: 4.60
"""

VULKAN_SUMMARY = """\
Devices:
========
GPU0:
\tapiVersion         = 1.4.335
\tdriverVersion      = 26.0.8
\tvendorID           = 0x8086
\tdeviceID           = 0x5916
\tdeviceType         = PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU
\tdeviceName         = Intel(R) HD Graphics 620 (KBL GT2)
\tdriverID           = DRIVER_ID_INTEL_OPEN_SOURCE_MESA
\tdriverName         = Intel open-source Mesa driver
GPU1:
\tapiVersion         = 1.4.335
\tvendorID           = 0x10005
\tdeviceID           = 0x0000
\tdeviceType         = PHYSICAL_DEVICE_TYPE_CPU
\tdeviceName         = llvmpipe
"""

VULKAN_LAYERS = """\
Layers: count = 3
==================
VK_LAYER_MESA_device_select (Linux device selection layer) Vulkan version 1.4.303, layer version 1:
\tLayer Extensions: count = 0
VK_LAYER_MESA_anti_lag (Open-source implementation of the VK_AMD_anti_lag extension.) Vulkan version 1.4.303, layer version 1:
\tLayer Extensions: count = 0
VK_LAYER_MANGOHUD_overlay_x86_64 (Vulkan Hud Overlay) Vulkan version 1.3.0, layer version 1:
"""

XRANDR = """\
Screen 0: minimum 16 x 16, current 1920 x 1080, maximum 32767 x 32767
eDP-1 connected primary 1920x1080+0+0 (normal left inverted right x axis y axis) 310mm x 170mm
   1920x1080     59.96*+
   1280x720      60.00
HDMI-1 disconnected (normal left inverted right x axis y axis)
"""


def test_parse_lspci_groups_without_blank_lines():
    devices = parse_lspci(LSPCI)
    assert [device["pci_id"] for device in devices] == ["8086:5916", "10de:134e"]
    assert devices[0]["vendor"] == "intel"
    assert devices[0]["driver"] == "i915"
    assert devices[1]["vendor"] == "nvidia"
    assert "GeForce 930MX" in devices[1]["name"]


def test_parse_glxinfo():
    info = parse_glxinfo(GLX)
    assert info["vendor"] == "Intel"
    assert info["video_memory_mb"] == 7816
    assert info["unified_memory"] is True
    assert info["direct_rendering"] is True
    assert "Mesa" in info["version"]


def test_parse_vulkan_summary():
    devices = parse_vulkan_summary(VULKAN_SUMMARY)
    assert len(devices) == 2
    assert devices[0]["vendor_id"] == "0x8086"
    assert devices[0]["device_id"] == "0x5916"
    assert devices[0]["device_type"].endswith("INTEGRATED_GPU")
    assert devices[1]["device_type"].endswith("CPU")


def test_parse_vulkan_layers():
    layers = parse_vulkan_layers(VULKAN_LAYERS)
    assert "VK_LAYER_MESA_anti_lag" in layers
    assert "VK_LAYER_MANGOHUD_overlay_x86_64" in layers


def test_parse_vulkan_extensions():
    text = """\
GPU0:
Device Extensions: count = 2
\tVK_KHR_swapchain : extension revision 70
\tVK_KHR_synchronization2 : extension revision 1

GPU1:
Device Extensions: count = 1
\tVK_KHR_swapchain : extension revision 70
"""
    extensions = parse_vulkan_device_extensions(text)
    assert extensions[0] == ["VK_KHR_swapchain", "VK_KHR_synchronization2"]
    assert extensions[1] == ["VK_KHR_swapchain"]


def test_parse_xrandr():
    display = parse_xrandr(XRANDR)
    assert display.width == 1920
    assert display.height == 1080
    assert display.refresh_hz == 59.96
    assert display.outputs[0].primary is True
    assert display.outputs[1].connected is False


def test_parse_meminfo():
    values = parse_meminfo("MemTotal:       8000000 kB\nMemAvailable:   4000000 kB\n")
    assert values["MemTotal"] == 7812
    assert values["MemAvailable"] == 3906
