# Intel HD Graphics 620 profile

Target machine: Dell Latitude 5480, i5-7300U, 8 GB shared RAM, HD 620
(`8086:5916`), Mesa 26.0.8 (iris/ANV), Ubuntu 26.04, 1920x1080 @ 60 Hz.

## Recommended settings

| Setting | Value |
|---------|-------|
| Render resolution | 960x540 (performance) |
| Upscale target | 1920x1080 |
| FSR | FSR 1.0, strength 2 |
| GameMode | on |
| MangoHud | on |
| Gamescope | on when installed |
| Shader cache | `MESA_SHADER_CACHE_MAX_SIZE=4G` |
| OpenGL threading | `mesa_glthread=true` |
| Frame generation | off / unavailable |

The recommendation is produced by:

```bash
gpuforge optimise --write
```

## What is actually supported here

From `gpuforge capabilities`:

- **Supported:** Mesa threaded GL, persistent shader cache, Vulkan immediate
  present mode (experimental), ANV queue-thread toggle (experimental), GameMode,
  MangoHud, Proton FSR 1.0, Mesa anti-lag layer, vsync-off benchmarking.
- **Unavailable:** Gamescope FSR (Gamescope not installed), LSFG-VK frame
  generation (not installed).

## Honest expectations

The HD 620 has 24 execution units and shares system memory with a 2-core CPU.
The realistic target is **720p-class rendering** in older or lighter titles:

- 960x540–1024x576 for demanding 2010s AAA games;
- 1280x720 for lighter titles;
- native 1080p only for old/2D/esports titles with reduced settings.

FSR 1.0 is shader-based and runs on Intel, but softens the image and UI text.
Do not stack Gamescope FSR and Proton FSR; pick one.

## Environment details

```bash
# OpenGL titles
export mesa_glthread=true
export MESA_SHADER_CACHE_MAX_SIZE=4G

# Proton FSR 1.0 (fullscreen/borderless)
export WINE_FULLSCREEN_FSR=1
export WINE_FULLSCREEN_FSR_STRENGTH=2

# Optional, tearing allowed:
export MESA_VK_WSI_PRESENT_MODE=immediate
```

## Measurement

The only end-to-end measurement so far is the synthetic `vkcube` demo (see
`BENCHMARK-RESULTS.md`). It validates the MangoHud/compare pipeline, not game
performance. Run a real title before trusting any profile default:

```bash
gpuforge benchmark --duration 30 -- <game-command>
gpuforge compare before.json after.json
```
