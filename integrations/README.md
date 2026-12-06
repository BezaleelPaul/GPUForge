# Integrations

GPUForge uses existing, well-tested Linux tools rather than patching drivers:

| Tool | Purpose | GPUForge command |
|------|---------|------------------|
| Mesa | OpenGL/Vulkan driver | `capabilities`, `optimise` |
| GameMode | CPU/GPU scheduling while a game runs | `launch` |
| MangoHud | FPS/frame-time telemetry and CSV logs | `benchmark` |
| Gamescope | Resolution scaling + FSR compositor | `launch` (if installed) |
| Steam/Proton | Windows game compatibility + FSR | `profiles`, `launch --game` |

Nothing here is installed automatically. `gpuforge install` prints the exact
Ubuntu packages; `gpuforge install --apply` is the only command that would run
`apt-get`, and it asks for that explicit flag.
