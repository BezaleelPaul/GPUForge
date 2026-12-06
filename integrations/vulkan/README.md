# Vulkan integration notes

GPUForge reads `vulkaninfo` and only enables layers it can see.

## Verify devices and layers

```bash
vulkaninfo --summary
vulkaninfo | sed -n '/^Layers:/,/^Devices:/p'
```

## MangoHud layer

MangoHud is already usable through `MANGOHUD=1` or the `mangohud` wrapper.
GPUForge prefers the wrapper for launch and the environment variable for
benchmark logging.

## Mesa anti-lag

If `VK_LAYER_MESA_anti_lag` exists, you can test it:

```bash
VK_INSTANCE_LAYERS=VK_LAYER_MESA_anti_lag <game-command>
```

It only helps titles that use `VK_AMD_anti_lag`. GPUForge keeps this
experimental and does not enable it by default.

## Frame generation

GPUForge does not pretend LSFG-VK works. It checks for an executable, library,
layer manifest, or config, and reports the exact reason when it is unavailable.
Generated frames are always reported separately from game-rendered FPS.
