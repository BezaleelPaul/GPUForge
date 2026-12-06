# Next milestones

Ordered by what would most improve real, measured value on this hardware.

1. **Install and benchmark real games.** The Steam library is empty. Add at least
   one of GTA IV, Far Cry 3, Tomb Raider 2013 or CS2, then run before/after
   benchmarks with `gpuforge benchmark --duration 60`.
2. **Validate the nine supported capabilities** on those titles and demote any
   that regress (start with `mesa_glthread` and the shader-cache size).
3. **Install Gamescope** (`sudo apt install gamescope`) and measure the FSR
   upscaler path against Proton FSR; remove the loser from the recommendation.
4. **Add per-game verified flags** only after two clean runs; keep the default
   profile conservative until then.
5. **Add a long-run thermal test** (10–15 minutes) to detect throttling on the
   i5-7300U and adjust presets by temperature.
6. **Improve MangoHud OpenGL logging** or add a second telemetry backend for
   OpenGL-only titles.
7. **Add a CI workflow** that runs `scripts/run-tests.sh` on Ubuntu with mocked
   hardware; keep the real-hardware checks local.
8. **Package for Ubuntu** (a Debian package or a pipx-installable wheel) while
   keeping the zero-dependency source install.
9. **Add optional LSFG-VK integration** behind the existing interface once a
   real installation exists; never enable it on unsupported GPUs.
10. **Evaluate AMD/NVIDIA adapters on real hardware**; the code is present but
    unmeasured on this machine.
