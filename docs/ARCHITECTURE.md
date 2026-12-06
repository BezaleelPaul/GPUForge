# Architecture

GPUForge is a standard-library Python package with thin vendor adapters. There
is no daemon, no database and no network access.

## Data flow

```
argv
 └─ cli/main.py
     ├─ hardware/detect.py ──> DetectionReport (system, gpus, display, tools,
     │                          vulkan layers, thermal, caches)
     ├─ capabilities/registry.py
     │    ├─ adapters/<vendor>/adapter.py  (OptimizationSpec tables)
     │    ├─ capabilities/context.py       (convenience accessors)
     │    └─ framegen/lsfg.py              (honest availability check)
     ├─ profiles/manager.py                (built-in + user + Steam libraries)
     ├─ rendering/launch.py                (env + wrapper chain)
     ├─ benchmarking/runner.py             (MangoHud, CSV, JSON result)
     └─ safety/journal.py                  (local JSONL audit trail)
```

## Module responsibilities

| Module | Responsibility |
|--------|----------------|
| `core/paths.py` | XDG-aware config/state/cache locations |
| `core/schema.py` | Typed detection containers |
| `core/util.py` | Subprocess runner, JSON, atomic writes, formatting |
| `hardware/detect.py` | Live detection + pure parsers (unit-tested); includes GPU frequency limits |
| `drivers/mesa.py` | Mesa version and driver-kind classification |
| `capabilities/registry.py` | Support checks, recommendation, env merging |
| `adapters/*` | Vendor-specific optimisation specs and starting profiles |
| `profiles/manager.py` | Game profile schema, aliases, Steam VDF/manifest parsing |
| `rendering/resolution.py` | Presets, aspect-preserving maths, validation |
| `rendering/launch.py` | `gamemoderun` → `gamescope` → `mangohud` → game |
| `upscaling/fsr.py` | FSR quality/scale planning, Proton and Gamescope args |
| `benchmarking/*` | MangoHud CSV parsing, run supervision, stats, comparison |
| `framegen/lsfg.py` | Executable/library/layer/config detection |
| `shaders/cache.py` | Cache inventory; clearing only with `--yes` |
| `memory/meminfo.py` | RAM, zram and `/proc/pressure/memory` |
| `thermal/sensors.py` | `sensors -j`, sysfs fallback, warnings |
| `monitor/monitor.py` | Live one-line or JSON samples |
| `safety/journal.py` | Append-only local journal and profile restore |
| `telemetry/report.py` | Combined JSON/text report |
| `compatibility/matrix.py` | Static hardware matrix and matching |

## Launch chain

`build_plan()` constructs the process chain from the inside out:

```
game
  → mangohud game                     (telemetry, if installed)
  → gamescope ... -- mangohud game     (if installed + requested)
  → gamemoderun gamescope ... game     (if installed + requested)
```

All environment variables are attached to the child process only. Nothing is
written to shell profiles.

## Profile consumption

`gpuforge optimise --write` writes `~/.config/gpuforge/profile.json` (the system
default). `gpuforge profiles --create NAME` writes a game entry to
`~/.config/gpuforge/profiles.json`. Both `launch` and `benchmark` load the saved
profile first and only fall back to the live recommendation when no saved
profile exists. CLI flags (`--render`, `--preset`, `--fsr`, ...) override the
saved values for that run.

## Dashboard

`gpuforge dashboard` combines hardware, driver, GPU frequency, capability
counts, recommended profile, thermal, memory and frame-generation status in one
terminal view (`--json` for scripting).

## Safety model

- Every optimisation has `risk`, `expected_benefit`, `potential_cost`,
  `activation`, `rollback`, `requires` and `benchmark_required` metadata.
- Experimental and benchmark-only options are excluded from recommendations.
- Device/feature checks are explicit; unsupported features return a reason.
- No `subprocess` call uses `shell=True`.
- The only privileged path is `gpuforge install --apply` (fixed apt package
  list, never PPAs).
- `restore` deletes only GPUForge-generated profile files.
