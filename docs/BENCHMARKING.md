# Benchmarking

GPUForge uses **MangoHud CSV logging** for Vulkan applications. It parses the
real log and reports average FPS, minimum FPS, 1% lows, 0.1% lows, p99 frame
time and frame-time consistency. It never fabricates a number.

## Basic run

```bash
gpuforge benchmark --duration 30 -- <game-command>
```

Examples:

```bash
gpuforge benchmark --duration 60 -- ./MyGame
gpuforge benchmark --duration 30 --game "Grand Theft Auto IV"
gpuforge benchmark --duration 30 --optimise -- <game-command>
```

`--optimise` applies the recommended process environment (shader cache,
glthread, FSR, GameMode/HUD are still your launch choice).

Outputs:

```
~/.local/state/gpuforge/benchmarks/<timestamp>-<label>/
├── result-<label>.json
├── <app>_<date>.csv          # raw MangoHud samples
└── <app>_<date>_summary.csv  # MangoHud summary
```

## Compare

```bash
gpuforge compare before/result-x.json after/result-x.json
gpuforge compare before.json after.json --json --output comparison.json
```

The comparison scores average FPS, 1% lows and frame-time stability. It never
counts generated frames as real FPS.

## Method

1. Fix the in-game scene, settings and resolution for both runs.
2. Plug in AC power; wait for the laptop to cool between runs.
3. Warm up for 30–60 seconds before logging.
4. Use the same duration (30–60 s) for both runs.
5. Run each configuration at least twice; keep the better run only if the
   difference is consistent.
6. Change one variable at a time.
7. Check 1% lows and p99 frame time, not only average FPS.

## Known measurement limitations

- MangoHud CSV logging is reliable for **Vulkan** here. It produced no CSV for
  an OpenGL `glxgears` run in this build; GPUForge reports that explicitly.
- GPU load and GPU temperature are not exposed by MangoHud on this iGPU; they
  appear as 0/unavailable. Do not treat 0% as real load.
- The first seconds include shader compilation and window creation. Discard or
  warm up before comparing.
- `MESA_VK_WSI_PRESENT_MODE=immediate` can raise the displayed rate and lower
  latency but allows tearing. It is a trade-off, not a free win.
- Frame generation, if installed later, is reported separately and excluded
  from real-FPS comparisons.

## Raw data

The synthetic validation run is stored in `reports/demo/`. See
`BENCHMARK-RESULTS.md`.
