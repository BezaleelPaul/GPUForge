"""Resolution parsing, validation and preset maths."""

from __future__ import annotations

import re
from dataclasses import dataclass

PRESETS: dict[str, tuple[int, int] | None] = {
    "ultra_performance": (640, 360),
    "extreme_performance": (800, 450),
    "performance": (960, 540),
    "balanced": (1024, 576),
    "quality": (1152, 648),
    "native": None,
}

_RESOLUTION_RE = re.compile(r"^\s*(\d{1,5})\s*[xX]\s*(\d{1,5})\s*$")


class ResolutionError(ValueError):
    """Raised for an invalid or unsupported resolution."""


@dataclass(frozen=True)
class Resolution:
    width: int
    height: int

    def __str__(self) -> str:
        return f"{self.width}x{self.height}"

    @property
    def aspect(self) -> float:
        return self.width / self.height

    def to_dict(self) -> dict[str, int]:
        return {"width": self.width, "height": self.height}


def parse_resolution(text: str) -> Resolution:
    match = _RESOLUTION_RE.match(str(text))
    if not match:
        raise ResolutionError(f"invalid resolution {text!r}; expected WIDTHxHEIGHT, e.g. 960x540")
    width, height = int(match.group(1)), int(match.group(2))
    validate_resolution(width, height)
    return Resolution(width, height)


def validate_resolution(width: int, height: int, display: Resolution | None = None) -> None:
    if width <= 0 or height <= 0:
        raise ResolutionError("resolution must be positive")
    if width < 8 or height < 8:
        raise ResolutionError("resolution is too small to be useful")
    if width > 16384 or height > 16384:
        raise ResolutionError("resolution is unreasonably large")
    if width % 2 or height % 2:
        raise ResolutionError(
            f"{width}x{height} has an odd dimension; use even dimensions for FSR and scaling"
        )
    if display and (width > display.width * 2 or height > display.height * 2):
        raise ResolutionError(
            f"{width}x{height} is more than twice the display resolution "
            f"({display.width}x{display.height})"
        )


def resolution_from_value(value: str | None, display: Resolution | None) -> Resolution:
    if not value or value.lower() == "native":
        if display is None:
            raise ResolutionError("cannot use native resolution: display size unknown")
        return display
    return parse_resolution(value)


def presets_for(display: Resolution) -> dict[str, Resolution]:
    """Return presets adjusted to the display aspect ratio."""
    result: dict[str, Resolution] = {}
    for name, size in PRESETS.items():
        if size is None:
            result[name] = display
            continue
        width = size[0]
        # Preserve the display aspect ratio and keep dimensions even.
        height = round(width / display.aspect)
        height += height % 2
        if width > display.width or height > display.height:
            width = display.width
            height = display.height
        result[name] = Resolution(width, height)
    return result


def resolve(preset: str | None, display: Resolution | None, custom: str | None = None) -> Resolution:
    if custom:
        if str(custom).lower() == "native":
            if display is None:
                raise ResolutionError("display resolution is unknown; pass --render WIDTHxHEIGHT")
            return display
        return parse_resolution(custom)
    if display is None:
        raise ResolutionError("display resolution is unknown; pass --render WIDTHxHEIGHT")
    table = presets_for(display)
    key = (preset or "native").lower().replace("-", "_")
    if key not in table:
        raise ResolutionError(
            f"unknown preset {preset!r}; choose one of: {', '.join(sorted(table))}"
        )
    return table[key]
