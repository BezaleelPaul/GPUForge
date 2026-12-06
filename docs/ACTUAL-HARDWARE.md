# Actual hardware diagnostic

Generated from this machine with `gpuforge hardware`, `gpuforge doctor`,
`gpuforge capabilities` and `gpuforge report`.

Machine-readable sources:

- `docs/hardware.json`
- `docs/capabilities.json`
- `docs/doctor.json`
- `docs/report.json`
- `docs/report.txt`

## Summary

| Item | Value |
|------|-------|
| System | Ubuntu 26.04 LTS |
| Kernel | 7.0.0-44-generic |
| Desktop | ubuntu:GNOME, Wayland |
| CPU | Intel Core i5-7300U, 2 physical / 4 logical cores |
| RAM | 7.6 GiB total |
| GPU | Intel HD Graphics 620 (`8086:5916`), integrated |
| Kernel driver | `i915` |
| Render node | `/dev/dri/renderD128` |
| OpenGL | 4.6, Mesa 26.0.8 (iris) |
| Vulkan | 1.4.335 (ANV) |
| Display | 1920x1080 @ 59.96 Hz |
| MangoHud | 0.8.2~rc2 |
| GameMode | 1.8.2 |
| Gamescope | not installed |
| LSFG-VK | not installed |
| Steam | installed (library empty) |
| Sensors | available (coretemp, pch, fan) |
| GPU frequency | 300–1100 MHz (RPn 300, RP0/boost 1100); dynamic, not locked |
| CPU profile | `performance`, EPP `performance`, ~3.5 GHz (range 400–3500) |
| RAM channels | **1× 8 GB DDR4-2133, single-channel** (second slot empty) |
| glmark2 score | 818 (800x600 off-screen, 3 s/scene) |

## GPU frequency

The GPU is **not hardlocked**. Kernel limits are 300–1100 MHz. Under four
parallel Vulkan loads it reached 850 MHz actual / ~1067 MHz requested, with no
throttle counters and no p-state limit. MangoHud's `gpu_core_clock` field is
unreliable on this i915 setup (it logs a flat 300 MHz). See
`GPU-FREQUENCY.md` for the full investigation.

The CPU is pinned near 3.5 GHz by the `performance` platform profile and
`performance` EPP, not by a hardware lock. Use `powerprofilesctl set balanced`
for cooler/quieter daily use.

## Capability decisions

Supported (9 of 11):

- `intel.mesa_glthread`
- `intel.shader_cache`
- `intel.vk_present_immediate` (experimental)
- `intel.anv_queue_thread` (experimental)
- `generic.gamemode`
- `generic.mangohud`
- `generic.proton_fsr`
- `generic.anti_lag` (experimental)
- `generic.vblank_off` (benchmark only)

Unsupported:

- `generic.gamescope_fsr` — Gamescope is not installed.
- `framegen.lsfg_vk` — no LSFG-VK executable, library, layer manifest or config.

## Actual optimisations supported here

The honest answer for this laptop: resolution scaling + FSR 1.0 (via Proton, or
Gamescope after installing it), Mesa shader caching, threaded OpenGL, GameMode,
MangoHud measurement, and optional Mesa anti-lag. Frame generation and the
highest-quality settings are not realistic on an HD 620.

Regenerate:

```bash
gpuforge hardware --json > docs/hardware.json
gpuforge capabilities --json > docs/capabilities.json
gpuforge doctor --json > docs/doctor.json
gpuforge report --json --output docs/report.json
gpuforge report --format text --output docs/report.txt
```
