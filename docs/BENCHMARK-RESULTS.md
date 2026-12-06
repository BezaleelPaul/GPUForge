# Benchmark results

## Scope and honesty statement

The Steam library on this machine contained **no installed games** (no
`appmanifest_*.acf` files), so no real game could be benchmarked. The end-to-end
pipeline was validated with **vkcube**, a Vulkan demo that is clearly not a game.

These numbers prove that MangoHud logging, CSV parsing, JSON output and comparison
work. They are **not** a claim about game FPS.

## Environment

- Dell Latitude 5480, i5-7300U (2c/4t), 7.6 GiB RAM
- Intel HD Graphics 620, Mesa 26.0.8 / ANV, Wayland
- 1920x1080 @ 59.96 Hz
- MangoHud 0.8.2, ~30 samples per 6-second run

## Runs

| Run | Duration | Average FPS | 1% low | 0.1% low | p99 frame time | Consistency |
|-----|----------|-------------|--------|----------|----------------|-------------|
| `vkcube` baseline | 6 s | 59.58 | 52.57 | 52.57 | 18.42 ms | 0.03 |
| `vkcube` + `MESA_VK_WSI_PRESENT_MODE=immediate` | 6 s | 76.06 | 59.58 | 59.58 | 16.78 ms | 0.22 |

Delta: **+27.7% average FPS**, **+13.3% 1% low**, **-8.9% p99 frame time**.
The frame-time consistency metric was worse in the immediate run, which is why
real-game validation matters: a higher average is not automatically a better
experience.

## Reproduce

```bash
./scripts/benchmark-demo.sh
```

Raw files:

```
reports/demo/baseline/result-vkcube-baseline.json
reports/demo/baseline/vkcube_*.csv
reports/demo/immediate/result-vkcube-immediate.json
reports/demo/immediate/vkcube_*.csv
```

## Power profile comparison (measured)

`glmark2 --off-screen -b 'terrain:duration=5'`, alternating profiles:

| Profile | Terrain FPS | Notes |
|---------|-------------|-------|
| performance | 78, 75, 75 | CPU pinned ~3.5 GHz, fan up to 5401 RPM |
| balanced | 91, 84, 90 | CPU 2.9–3.5 GHz, fan ~4720 RPM |

Balanced was ~13–20% faster on this iGPU scene and quieter. This is one scene,
not a game, and background apps were running; still, it is a real measurement.
The machine now defaults to `balanced`, and GameMode does not force
`performance`.

## What is still missing

- Real game profiles have not been measured (none installed).
- No game was tested with Gamescope (not installed) or LSFG-VK (not installed).
- Long-session thermal throttling was not measured.

Do not copy the +27.7% figure into a game-performance claim. Run
`gpuforge benchmark` on the actual title before and after each change.
