# Gamescope integration

Gamescope is optional. GPUForge detects it and only uses it when present.

Install (Ubuntu):

```bash
sudo apt install gamescope
```

Render at 960x540 and upscale to a 1920x1080 display with FSR 1.0:

```bash
gpuforge launch --render 960x540 -- <game-command>
```

Equivalent manual command on Wayland:

```bash
gamescope --backend wayland --expose-wayland \
  -W 1920 -H 1080 -w 960 -h 540 \
  -F fsr --fsr-sharpness 2 -f -- <game-command>
```

On X11, omit `--backend wayland --expose-wayland`.

Notes:

- `-w/-h` is the internal render resolution; `-W/-H` is the output.
- `-r` is **refresh rate**, not resolution — GPUForge no longer uses it for scaling.
- `-F fsr` enables FSR 1.0 upscaling.
- `--fsr-sharpness` is 0-20 (lower is sharper).
- Some native Wayland games and anti-cheat titles do not work well under Gamescope.
- Always benchmark: compositor overhead can outweigh the resolution gain on very weak GPUs.
