# AMD and NVIDIA adapter architecture

GPUForge ships vendor adapters for Intel, AMD, NVIDIA and generic hardware. Only
Intel was physically present on the development machine, so AMD/NVIDIA support
is capability-driven and **not measured here**. The code never assumes a vendor
is present.

## Common interface

Each `adapters/<vendor>/adapter.py` exposes:

- `VENDOR`, `DISPLAY_NAME`
- `SPECS: tuple[OptimizationSpec, ...]`
- `matches(gpu)` (where useful)
- `recommended_profile(report) -> dict`

`capabilities/registry.py` aggregates the specs for every detected vendor,
then runs a support check for each id.

## AMD

Detected via `1002:*` PCI IDs and `amdgpu`.

| Optimisation | Environment | Risk | Notes |
|--------------|-------------|------|-------|
| `amd.mesa_glthread` | `mesa_glthread=true` | low | CPU-bound OpenGL titles |
| `amd.radv` | `AMD_VULKAN_ICD=RADV` | low | avoid a wrong/legacy Vulkan ICD |
| `amd.vk_present_immediate` | `MESA_VK_WSI_PRESENT_MODE=immediate` | medium | tearing, experimental |

Recommended starting preset: `balanced` for integrated, `native` for discrete.

## NVIDIA

Detected via `10de:*`. Distinguishes the proprietary driver from `nouveau`.

| Optimisation | Environment | Risk | Notes |
|--------------|-------------|------|-------|
| `nvidia.shader_cache` | `__GL_SHADER_DISK_CACHE=1`, `__GL_SHADER_DISK_CACHE_SKIP_CLEANUP=1` | low | persistent GLSL cache |
| `nvidia.threaded_gl` | `__GL_THREADED_OPTIMIZATIONS=1` | low | OpenGL CPU utilisation |
| `nvidia.prime_offload` | `__NV_PRIME_RENDER_OFFLOAD=1`, `__GLX_VENDOR_LIBRARY_NAME=nvidia`, `__VK_LAYER_NV_optimus=NVIDIA_only` | medium | only if a second GPU exists |
| `nvidia.nvapi` | `PROTON_ENABLE_NVAPI=1`, `DXVK_ENABLE_NVAPI=1` | medium | Proton/DXVK titles |

`nvidia.prime_offload` is deliberately **unsupported** when only one GPU is
detected. The GeForce 930MX mentioned in the brief was **not present** in
`lspci` on this machine (`10de:*` absent), so it was not tested.

## Generic

Available on any vendor:

- GameMode (`gamemoderun`)
- MangoHud telemetry
- Proton FSR 1.0
- Gamescope FSR (only if Gamescope is installed)
- Mesa anti-lag layer (only if the layer is present)
- vsync-off (benchmarking only)
- LSFG-VK frame generation (only if a real installation is detected)

## Compatibility matrix

`gpuforge matrix` prints the static matrix. It is informative, not a guarantee
of performance.
