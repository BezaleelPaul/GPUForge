# Steam launch options

GPUForge can build these for you (`gpuforge launch --game "..."`), but the raw
form is useful in Steam's *Properties → Launch Options*.

## GameMode + MangoHud

```text
gamemoderun mangohud %command%
```

## Gamescope 960x540 → 1080p with FSR (Wayland)

```text
gamemoderun gamescope --backend wayland --expose-wayland -W 1920 -H 1080 -w 960 -h 540 -F fsr --fsr-sharpness 2 -f -- mangohud %command%
```

On X11, omit `--backend wayland --expose-wayland`. `-w/-h` is the render size; `-W/-H` is the output size. `-r` is refresh rate, not resolution.

## Proton FSR 1.0 (no Gamescope)

```text
WINE_FULLSCREEN_FSR=1 WINE_FULLSCREEN_FSR_STRENGTH=2 gamemoderun mangohud %command%
```

Notes:

- Proton FSR requires the game to run fullscreen or borderless fullscreen.
- Set the in-game resolution to the render resolution; Proton upscales it.
- Do not stack Gamescope FSR and Proton FSR at the same time.
- Use `gpuforge benchmark --game "..."` before and after to verify a real gain.
