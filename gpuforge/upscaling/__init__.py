"""FSR upscaling helpers."""

from gpuforge.upscaling.fsr import (
    FSR_QUALITY,
    FsrError,
    FsrPlan,
    explain,
    gamescope_args,
    plan,
    proton_env,
    validate_strength,
)

__all__ = [
    "FSR_QUALITY",
    "FsrError",
    "FsrPlan",
    "explain",
    "gamescope_args",
    "plan",
    "proton_env",
    "validate_strength",
]
