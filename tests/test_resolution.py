from __future__ import annotations

import pytest

from gpuforge.rendering.resolution import (
    PRESETS,
    Resolution,
    ResolutionError,
    parse_resolution,
    presets_for,
    resolve,
    validate_resolution,
)


def test_parse_resolution_ok():
    assert parse_resolution("960x540") == Resolution(960, 540)
    assert parse_resolution(" 1280 X 720 ") == Resolution(1280, 720)


@pytest.mark.parametrize("value", ["", "960", "960x", "abcxdef", "0x0", "-960x540", "961x541"])
def test_parse_resolution_invalid(value):
    with pytest.raises(ResolutionError):
        parse_resolution(value)


def test_validate_rejects_huge_and_odd():
    with pytest.raises(ResolutionError):
        validate_resolution(16385, 100)
    with pytest.raises(ResolutionError):
        validate_resolution(999, 501)


def test_presets_preserve_aspect_ratio():
    display = Resolution(1920, 1080)
    table = presets_for(display)
    assert set(table) == set(PRESETS)
    assert table["native"] == display
    assert table["performance"] == Resolution(960, 540)
    assert table["balanced"] == Resolution(1024, 576)
    for value in table.values():
        assert value.width % 2 == 0 and value.height % 2 == 0
        if value != display:
            assert abs(value.aspect - display.aspect) < 0.02


def test_ultrawide_presets_keep_aspect():
    display = Resolution(2560, 1080)
    table = presets_for(display)
    assert table["performance"].height == 406
    assert abs(table["performance"].aspect - display.aspect) < 0.02


def test_resolve_native_and_custom():
    display = Resolution(1920, 1080)
    assert resolve("native", display) == display
    assert resolve(None, display) == display
    assert resolve("performance", display) == Resolution(960, 540)
    assert resolve("quality", display, custom="1280x720") == Resolution(1280, 720)


def test_resolve_unknown_preset():
    with pytest.raises(ResolutionError):
        resolve("turbo", Resolution(1920, 1080))


def test_resolve_without_display_requires_custom():
    with pytest.raises(ResolutionError):
        resolve("performance", None)
