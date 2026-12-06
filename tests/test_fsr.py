from __future__ import annotations

import pytest

from gpuforge.rendering.resolution import Resolution
from gpuforge.upscaling.fsr import (
    FsrError,
    explain,
    gamescope_args,
    plan,
    proton_env,
    validate_strength,
)


def test_plan_performance():
    value = plan(Resolution(960, 540), Resolution(1920, 1080))
    assert value.scale == pytest.approx(0.5)
    assert value.quality == "performance"
    assert value.useful


def test_plan_native_not_useful():
    display = Resolution(1920, 1080)
    value = plan(display, display)
    assert value.scale == 1.0
    assert not value.useful
    assert "without a performance gain" in explain(value)


def test_proton_env_and_strength():
    assert proton_env(2) == {
        "WINE_FULLSCREEN_FSR": "1",
        "WINE_FULLSCREEN_FSR_STRENGTH": "2",
    }
    with pytest.raises(FsrError):
        validate_strength(9)
    with pytest.raises(FsrError):
        proton_env(-1)


def test_gamescope_args():
    args = gamescope_args(Resolution(960, 540), Resolution(1920, 1080), 2)
    assert args[:4] == ["-W", "1920", "-H", "1080"]
    assert "-w" in args and "960" in args
    assert "-h" in args and "540" in args
    assert "-F" in args and "fsr" in args
    assert "--fsr-sharpness" in args
