# Performance tier: Intel HD Graphics 620

## Verdict

The HD Graphics 620 is a **2016 entry-level integrated GPU**. It is roughly in
the class of a mobile **NVIDIA GeForce 920M/930M** or **AMD Radeon R7
M440/M445**. It is **not** equal to any current-generation discrete GPU, and it
is far below modern integrated graphics such as Iris Xe, Radeon 780M or Arc.

Closest current-generation *class*: the lowest-end integrated parts, such as
**AMD Radeon 610M** or **Intel UHD Graphics on N-series chips**. Even those are
newer and usually a little faster.

## Measured on this laptop

```bash
glmark2 --off-screen -b :duration=3
```

| Metric | Value |
|--------|-------|
| glmark2 score | **818** |
| Scene resolution | 800x600, off-screen |
| OpenGL | Mesa 26.0.8, HD Graphics 620 (KBL GT2) |
| GPU clock | 300–1100 MHz (dynamic; ~850 MHz under 4x load) |
| RAM | **1× 8 GB DDR4-2133, single-channel** |
| Background load | desktop + browser running |

`glmark2` is an OpenGL 2.0 relative benchmark, not a game. The score is useful
for before/after comparisons on the same machine, not as an absolute game FPS.

## Silicon

| Item | Value |
|------|-------|
| GPU | Intel HD Graphics 620 (Kaby Lake-U GT2) |
| Device ID | `8086:5916` |
| Execution units | 24 |
| Max clock | 1100 MHz |
| FP32 (theoretical) | ~422 GFLOPS |
| Memory | shared system RAM, **no dedicated VRAM** |
| Memory bandwidth here | **17.1 GB/s** (single-channel DDR4-2133) |
| Released | Kaby Lake announced **Q3 2016**; this Latitude 5480 is a **2017** model |

## What it beats

Approximate, game-dependent:

- Intel HD 4000 (Ivy Bridge, 2012)
- Intel HD 4600 (Haswell, 2013)
- Intel HD 5500 (Broadwell, 2015)
- Intel HD 520 / 530 (Skylake, 2015)
- NVIDIA GeForce 820M / 910M / 920M (roughly equal or slightly ahead)
- AMD Radeon R5 M330 / M430 (roughly)

## What it is comparable to

- NVIDIA GeForce 920M / 930M / 930MX (mobile, 2014–2016)
- AMD Radeon R7 M440 / M445
- Current lowest-end integrated: AMD Radeon 610M, Intel UHD on N-series

## What beats it

- NVIDIA GT 1030 (2017) — roughly 2–3× faster in games
- AMD RX 550, NVIDIA GTX 1050 — roughly 3–4× faster
- AMD Vega 8, Intel Iris Xe — roughly 4–5× faster
- AMD Radeon 780M, Intel Arc integrated — roughly 8–10× faster
- Any current discrete GPU (RTX 50 / RX 9000 / Arc B-series) — an order of
  magnitude or more

## The biggest bottleneck: single-channel RAM

`dmidecode`/`inxi` show:

```
DIMM A           8 GB DDR4-2133   (populated)
ChannelB-DIMM0   no module        (empty)
```

That gives **17.1 GB/s** instead of **34.1 GB/s** with dual-channel. Because the
iGPU has no VRAM, it shares this bandwidth. Adding a second 8 GB DDR4-2133 SODIMM
would:

- double memory bandwidth,
- improve iGPU FPS by roughly **20–40%** in bandwidth-bound games (not a
  guarantee),
- raise total RAM to 16 GB and reduce the current OOM/freeze pressure.

The laptop has two SODIMM slots and supports up to 32 GB. This is the single
most effective upgrade for this machine.

## Caveats

- No two GPUs are exactly equal across every game; driver, API, memory bandwidth
  and thermal limits change the result.
- The single-channel configuration here is below a typical dual-channel HD 620.
- Background applications lower the measured score.
- The GPU clock is dynamic and not locked (see `GPU-FREQUENCY.md`).
