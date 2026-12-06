# Known limitations

GPUForge is deliberately conservative and honest. These are current limits, not
hidden caveats.

## Hardware / environment

1. **No installed Steam games** were present in the detected library, so game
   profiles are unverified starting points. The only measured run is the
   synthetic vkcube demo.
2. **No discrete GPU** was detected. The GeForce 930MX mentioned in the brief was
   absent from `lspci`; NVIDIA code is capability-driven and untested here.
3. **GPU load and GPU temperature** are not exposed by MangoHud on this iGPU.
   They show as 0/unavailable.
4. **Gamescope is not installed**, so Gamescope FSR is unsupported here.
5. **LSFG-VK is not installed**, so frame generation is unavailable. GPUForge
   refuses to pretend otherwise.
6. **MangoHud OpenGL logging** produced no CSV in this build; Vulkan logging
   works. The benchmark command reports the failure instead of inventing data.
7. **MangoHud GPU clock is unreliable on i915.** It logged a constant 300 MHz
   even when the GPU was at 850 MHz. Use `gpuforge hardware`/`dashboard`,
   `intel_gpu_top`, or `/sys/class/drm/card*/gt_cur_freq_mhz`.
8. **Anti-cheat/proton compatibility** is game- and vendor-specific and outside
   GPUForge's control.

## Measurement

- Short runs (6 s) include shader compilation and window creation.
- VSync, compositor behaviour and the display refresh rate cap the measured FPS.
- `MESA_VK_WSI_PRESENT_MODE=immediate` trades image integrity (tearing) for
  latency/throughput.
- 1% low computation uses the worst 1% of samples; with few samples it equals the
  minimum.

## Features intentionally not implemented

- No driver modification or DKMS patching.
- No kernel/sysctl/systemd changes.
- No overclocking or voltage control.
- No automatic cache deletion (requires `cache clear --yes`).
- No cloud telemetry or remote API.
- No hardcoded per-game graphics settings (only render resolution, FSR and
  process wrappers).

## Upstream dependencies

- Mesa/ANV env names can change between releases.
- Gamescope/LSFG-VK/Proton features vary by version.
- NVIDIA results depend on the proprietary driver and PRIME setup.

Always re-run `gpuforge doctor` and `gpuforge benchmark` after driver upgrades.
