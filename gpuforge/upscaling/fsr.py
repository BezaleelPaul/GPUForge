"""FSR 1.0 guidance and launch arguments."""

from __future__ import annotations

from dataclasses import dataclass

from gpuforge.rendering.resolution import Resolution

FSR_QUALITY = {
    "ultra_quality": 0.77,
    "quality": 0.67,
    "balanced": 0.59,
    "performance": 0.50,
}

# WINE_FULLSCREEN_FSR_STRENGTH: 0 = sharpest, 5 = softest (Proton default 2).
FSR_STRENGTH_RANGE = (0, 5)


class FsrError(ValueError):
    pass


@dataclass(frozen=True)
class FsrPlan:
    render: Resolution
    display: Resolution
    scale: float
    quality: str

    @property
    def useful(self) -> bool:
        return self.scale < 0.999

    def to_dict(self) -> dict:
        return {
            "render": str(self.render),
            "display": str(self.display),
            "scale": round(self.scale, 3),
            "quality": self.quality,
            "useful": self.useful,
        }


def plan(render: Resolution, display: Resolution) -> FsrPlan:
    if render.width <= 0 or display.width <= 0:
        raise FsrError("invalid resolution")
    scale = render.width / display.width
    if scale >= 0.99:
        quality = "native"
    else:
        # Pick the nominal quality level closest to the actual linear scale.
        quality = min(FSR_QUALITY.items(), key=lambda item: abs(item[1] - scale))[0]
    return FsrPlan(render=render, display=display, scale=scale, quality=quality)


def validate_strength(strength: int) -> int:
    low, high = FSR_STRENGTH_RANGE
    if not low <= int(strength) <= high:
        raise FsrError(f"FSR strength must be between {low} and {high}")
    return int(strength)


def proton_env(strength: int = 2) -> dict[str, str]:
    strength = validate_strength(strength)
    return {
        "WINE_FULLSCREEN_FSR": "1",
        "WINE_FULLSCREEN_FSR_STRENGTH": str(strength),
    }


def gamescope_args(render: Resolution, display: Resolution, strength: int = 2) -> list[str]:
    strength = validate_strength(strength)
    return [
        "-W",
        str(display.width),
        "-H",
        str(display.height),
        "-w",
        str(render.width),
        "-h",
        str(render.height),
        "-F",
        "fsr",
        "--fsr-sharpness",
        str(strength),
    ]


def explain(plan_value: FsrPlan) -> str:
    if not plan_value.useful:
        return "Render and display resolution match; FSR would add softness without a performance gain."
    return (
        f"Rendering at {plan_value.render} and upscaling to {plan_value.display} "
        f"({plan_value.scale * 100:.0f}% linear scale, {plan_value.quality}). "
        "FSR 1.0 is shader-based and works on any GPU, but softens the image."
    )
