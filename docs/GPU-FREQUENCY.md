# GPU frequency investigation

Question: is the Intel HD 620 frequency hardlocked to a value?

**Answer: no.** The GPU is dynamically clocked by i915 RPS. The flat 300 MHz you
may see in MangoHud is a MangoHud reporting limitation on this i915 setup, not a
hardware lock.

## Limits exposed by the kernel

`/sys/class/drm/card1/` (the Intel card is `card1` here; `card0` does not exist):

| File | Value |
|------|-------|
| `gt_min_freq_mhz` | 300 |
| `gt_max_freq_mhz` | 1100 |
| `gt_boost_freq_mhz` | 1100 |
| `gt_RPn_freq_mhz` | 300 |
| `gt_RP1_freq_mhz` | 300 |
| `gt_RP0_freq_mhz` | 1100 |

`debugfs` (`/sys/kernel/debug/dri/1/i915_frequency_info`) confirmed:

```
RPS enabled? yes
Max non-overclocked (RP0) frequency: 1100MHz
Boost freq: 1100 MHz
Max freq: 1100 MHz
Render p-state limit: 255      # no restriction
```

`/sys/devices/system/cpu/cpu0/thermal_throttle/*_throttle_count` = `0`.

## Observed under load

| Workload | `gt_cur_freq_mhz` | `rps_act_freq_mhz` | Notes |
|----------|-------------------|--------------------|-------|
| Idle / desktop | 300–583 | 300–533 | dynamic |
| 1x `vkcube` | up to 783 | up to 550 | GPU only ~65% busy |
| 4x parallel `vkcube` | up to 1050–1067 requested | **850 actual** | clearly boosting |

`intel_gpu_top` during the parallel run reported requested 640 MHz / actual
572 MHz in one window and debugfs reported actual 850 MHz in another — the
clock moves continuously with load, power and thermal headroom.

## Why MangoHud says 300 MHz

MangoHud 0.8.2 logs `gpu_core_clock=300` on this i915 machine even when the GPU
is at 600–850 MHz. Its i915 clock probe is not reading the correct interface.
GPUForge now:

- reads the real values from `/sys/class/drm/card*/gt_*` and shows them in
  `gpuforge hardware`, `gpuforge dashboard` and `gpuforge monitor`;
- adds a benchmark note when MangoHud reports a constant GPU clock;
- tells you to use `intel_gpu_top` or sysfs for real clocks.

## CPU note (the actual "pinned" clock)

The CPU is currently pinned near its maximum, not the GPU:

- `platform_profile = performance`
- `energy_performance_preference = performance`
- all cores around 3.5 GHz even at moderate load

This is a power profile, not a hard lock (range 400–3500 MHz). To reduce heat,
fan noise and battery drain when not gaming:

```bash
powerprofilesctl set balanced
# or, for maximum savings:
powerprofilesctl set power-saver
```

Set it back to `performance` before a benchmark for consistency.
