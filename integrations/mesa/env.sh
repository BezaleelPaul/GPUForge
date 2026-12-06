#!/bin/sh
# Mesa environment used by the Intel HD 620 profile.
# Source this only for a quick manual test; GPUForge sets the same variables
# per-process without touching your shell configuration.
export MESA_SHADER_CACHE_MAX_SIZE=4G
export mesa_glthread=true
# Optional, tearing allowed for latency testing:
# export MESA_VK_WSI_PRESENT_MODE=immediate
