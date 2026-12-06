# GPUForge

A universal, honest, low-end GPU optimisation layer for Linux. It detects the
GPU, works out which optimisations are genuinely available, renders games at a
lower internal resolution with FSR upscaling, wraps them with GameMode and
MangoHud, and measures real game-rendered FPS.

Built and validated on a **Dell Latitude 5480**:

| Component | Detected |
|-----------|----------|
| CPU | Intel Core i5-7300U (2 cores / 4 threads) |
| RAM | 7.6 GiB |
| GPU | Intel HD Graphics 620, `8086:5916`, integrated |
| Kernel driver | `i915` |
| OpenGL | Mesa 26.0.8, OpenGL 4.6 (iris) |
| Vulkan | 1.4.335 (ANV) |
| Display | 1920x1080 @ 59.96 Hz, Wayland |
| OS | Ubuntu 26.04 LTS, kernel 7.0.0-44-generic |

GPUForge is **not** a driver patch, an overclocker, or a promise of magic FPS.
It only applies supported, reversible, process-local changes and tells you when
a feature is unavailable.

Performance tier: this is a **2016 entry-level iGPU**, roughly GeForce 920M/930M
class, measured at **glmark2 818** with single-channel RAM. See
[`docs/PERFORMANCE-TIER.md`](docs/PERFORMANCE-TIER.md).

What was actually changed on this machine (Gamescope, vkBasalt, power profile,
disabled services, cleanup): [`docs/APPLIED-IMPROVEMENTS.md`](docs/APPLIED-IMPROVEMENTS.md).

---

## Quick start (Ubuntu)

No root is required for normal use.

```bash
cd GPUForge
./scripts/install.sh          # creates ~/.local/bin/gpuforge

gpuforge doctor               # check hardware, drivers and optional tools
gpuforge hardware             # human-readable hardware report
gpuforge capabilities         # what is actually supported here
gpuforge optimise --write     # save a recommended profile
```

Install the optional tools (only if you want the related feature):

```bash
sudo apt update
sudo apt install mesa-utils vulkan-tools mangohud gamemode lm-sensors
# optional: sudo apt install gamescope
```

Launch a game with 960x540 render → 1080p FSR upscaling, GameMode and MangoHud:

```bash
gpuforge launch --render 960x540 -- <game-command>
```

Benchmark it (MangoHud CSV, real FPS only):

```bash
gpuforge benchmark --duration 30 -- <game-command>
gpuforge compare <before-result.json> <after-result.json>
```

Steam game from the built-in profiles:

```bash
gpuforge profiles --installed
gpuforge launch --game "Grand Theft Auto IV" --dry-run
gpuforge benchmark --game "Grand Theft Auto IV" --duration 30
```

Run without installing:

```bash
./bin/gpuforge doctor
python3 -m gpuforge doctor    # from the repo root with PYTHONPATH=.
```

---

## Commands

| Command | What it does |
|---------|--------------|
| `gpuforge doctor` | PASS/WARN/FAIL report for hardware, drivers, tools, memory, thermals |
| `gpuforge hardware [--json]` | GPU/CPU/RAM/display/tools/caches, including GPU frequency limits |
| `gpuforge capabilities [--json]` | Every optimisation with a support decision and reason |
| `gpuforge optimise [--write]` | Build a recommended profile; `--write` saves it |
| `gpuforge profiles [--installed\|--show\|--create]` | Built-in and user game profiles |
| `gpuforge launch [--game NAME] [--render WxH] -- <cmd>` | Build and run a safe launch plan |
| `gpuforge benchmark [--duration N] -- <cmd>` | Run under MangoHud and parse real FPS |
| `gpuforge compare A B` | Compare two benchmark JSON files |
| `gpuforge framegen status\|test` | Check/test optional LSFG-VK frame generation |
| `gpuforge monitor` | Live CPU/GPU/RAM/thermal readings |
| `gpuforge dashboard` | Combined hardware, capability, thermal and memory view |
| `gpuforge cache inspect\|clear` | Shader cache diagnostics; clearing requires `--yes` |
| `gpuforge memory` | RAM, zram and pressure diagnostics |
| `gpuforge matrix` | Hardware compatibility matrix |
| `gpuforge report [--output FILE]` | Full JSON/text diagnostic report |
| `gpuforge restore --yes` | Remove GPUForge-generated profiles |
| `gpuforge install [--apply]` | Show (or explicitly install) optional apt packages |

`--` separates GPUForge options from the game command. Anything after it is
passed through untouched.

---

## What it actually changes

Everything is **process-local**:

- environment variables such as `mesa_glthread`, `MESA_SHADER_CACHE_MAX_SIZE`,
  `WINE_FULLSCREEN_FSR`, `MESA_VK_WSI_PRESENT_MODE`;
- wrappers: `gamemoderun`, `mangohud`, `gamescope`;
- a JSON profile in `~/.config/gpuforge/`;
- a local JSONL journal in `~/.local/state/gpuforge/`.

It does **not**:

- edit drivers, kernel parameters, sysctl, systemd services or firmware;
- change CPU governors permanently;
- disable thermal or security protections;
- overclock;
- uninstall or kill your applications;
- upload telemetry.

The only command that can touch system packages is `gpuforge install --apply`,
which runs `apt-get install` for a fixed list of optional packages.

---

## Intel HD 620 profile

The first profile targets the HD 620 in this laptop:

- render **960x540** (performance) or **1024x576** (balanced), upscale to native;
- Mesa shader cache up to 4 GiB;
- `mesa_glthread=true` for OpenGL titles;
- GameMode + MangoHud;
- FSR 1.0 via Proton (or Gamescope when installed);
- frame generation **off** — LSFG-VK is not recommended on this iGPU.

See [`docs/INTEL-HD620.md`](docs/INTEL-HD620.md).

---

## Benchmark evidence (synthetic, clearly labelled)

No Steam games were installed in this machine's library, so the end-to-end
pipeline was validated with `vkcube`, a Vulkan demo — **not a game**. The numbers
below prove the measurement and comparison path works; they are not a game FPS
claim.

| Run | Average FPS | 1% low | p99 frame time |
|-----|-------------|--------|----------------|
| `vkcube` (default present mode) | 59.58 | 52.57 | 18.42 ms |
| `vkcube` + `MESA_VK_WSI_PRESENT_MODE=immediate` | 76.06 | 59.58 | 16.78 ms |

The second run is **27.7% higher average FPS** but allows tearing. Full details,
caveats and raw logs: [`docs/BENCHMARK-RESULTS.md`](docs/BENCHMARK-RESULTS.md).

Run the same demonstration yourself:

```bash
./scripts/benchmark-demo.sh
```

---

## Architecture

```
GPUForge/
├── gpuforge/
│   ├── cli/            argument parsing and commands
│   ├── core/           paths, schema, utilities
│   ├── hardware/       GPU/CPU/display/tool/thermal detection + pure parsers
│   ├── drivers/        Mesa/driver introspection
│   ├── capabilities/   support checks and recommendation engine
│   ├── profiles/       built-in + user game profiles, Steam libraries
│   ├── rendering/      resolution maths and launch-plan builder
│   ├── upscaling/      FSR 1.0 planning and arguments
│   ├── framegen/       LSFG-VK detection and honest status
│   ├── benchmarking/   MangoHud CSV parsing, runner, statistics, compare
│   ├── memory/         RAM/zram/pressure diagnostics
│   ├── scheduling/     GameMode detection
│   ├── thermal/        temperatures, fan, AC/battery
│   ├── shaders/        shader cache diagnostics
│   ├── safety/         journal and restore
│   ├── telemetry/      full report builder
│   ├── compatibility/  hardware matrix
│   └── monitor/        live readings
├── adapters/           intel / amd / nvidia / generic optimisation specs
├── integrations/       MangoHud, GameMode, Gamescope, Mesa, Vulkan, Steam
├── tests/              90 automated tests
├── docs/               reports and guides
├── scripts/            install, uninstall, test, benchmark demo
├── packaging/          release ZIP builder
└── bin/gpuforge        source-checkout launcher
```

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Testing

```bash
./scripts/run-tests.sh
```

Current results on this machine:

- `python -m compileall` — OK
- `ruff check gpuforge adapters tests` — **All checks passed**
- `pytest` — **90 passed**
- CLI smoke tests — OK

Details: [`docs/TEST-RESULTS.md`](docs/TEST-RESULTS.md).

---

## Known limitations

- **No real game benchmarks yet.** The Steam library has no installed games, so
  only the synthetic vkcube validation exists. Profiles are unverified starting
  points, not measured per-title settings.
- **OpenGL + MangoHud logging** may produce no CSV in this MangoHud build; the
  benchmark command reports this explicitly rather than inventing numbers.
- **GPU load/temperature** are not exposed by MangoHud for this iGPU; they show
  as unavailable/0.
- **MangoHud GPU core clock** is unreliable on this i915 setup (flat 300 MHz).
  `gpuforge hardware`/`dashboard` read the real sysfs values instead. See
  [`docs/GPU-FREQUENCY.md`](docs/GPU-FREQUENCY.md).
- **Gamescope** is not installed, so Gamescope FSR is detected as unavailable.
- **LSFG-VK** is not installed; frame generation is unavailable and disabled.
- **No discrete GPU** was detected (no usable NVIDIA 930MX in `lspci`).
- Upstream features (Gamescope, LSFG-VK, anti-cheat compatibility) can change.

Full list: [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md).

---

## Uninstall

```bash
./scripts/uninstall.sh          # remove the launcher
./scripts/uninstall.sh --purge  # also remove generated profiles/state
```

No system files were changed, so there is nothing else to revert.

---

## License

MIT. See [`LICENSE`](LICENSE).
