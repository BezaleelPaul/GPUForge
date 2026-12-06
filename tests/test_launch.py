from __future__ import annotations

from unittest.mock import patch

import pytest

from gpuforge.capabilities.registry import build, recommended_profile
from gpuforge.rendering.launch import build_plan
from gpuforge.rendering.resolution import ResolutionError
from tests.helpers import fake_lsfg, make_context


def _setup(tools=None):
    ctx = make_context(tools=tools)
    with patch("gpuforge.capabilities.registry.detect_lsfg", return_value=fake_lsfg(False)):
        caps = build(ctx)
    return ctx, caps, recommended_profile(ctx, caps)


def test_build_plan_wraps_with_gamemode_and_hud():
    ctx, caps, profile = _setup()
    plan = build_plan(ctx, profile, ["vkcube"], caps, render="960x540")
    assert plan.argv == ["gamemoderun", "mangohud", "vkcube"]
    assert plan.render == {"width": 960, "height": 540}
    assert plan.display == {"width": 1920, "height": 1080}
    assert plan.env["MESA_SHADER_CACHE_MAX_SIZE"] == "4G"
    assert "gamemoderun" in plan.wrappers and "mangohud" in plan.wrappers


def test_build_plan_uses_gamescope_when_available():
    ctx, caps, profile = _setup(tools={"gamescope": True})
    plan = build_plan(ctx, profile, ["vkcube"], caps, render="960x540", use_gamescope=True)
    assert plan.argv[:6] == [
        "gamemoderun",
        "gamescope",
        "--backend",
        "wayland",
        "--expose-wayland",
        "-W",
    ]
    assert "-W" in plan.argv and "1920" in plan.argv
    assert "-H" in plan.argv and "1080" in plan.argv
    assert "-w" in plan.argv and "960" in plan.argv
    assert "-h" in plan.argv and "540" in plan.argv
    assert "-F" in plan.argv and "fsr" in plan.argv
    assert "--" in plan.argv
    assert plan.argv[-1] == "vkcube"


def test_build_plan_gamescope_x11_has_no_wayland_flags():
    ctx, caps, profile = _setup(tools={"gamescope": True})
    ctx.system.session_type = "x11"
    plan = build_plan(ctx, profile, ["vkcube"], caps, render="960x540", use_gamescope=True)
    assert "--backend" not in plan.argv
    assert "--expose-wayland" not in plan.argv


def test_build_plan_without_wrappers():
    ctx, caps, profile = _setup()
    plan = build_plan(
        ctx,
        profile,
        ["vkcube"],
        caps,
        render="1280x720",
        use_gamemode=False,
        use_mangohud=False,
        use_gamescope=False,
    )
    assert plan.argv == ["vkcube"]
    assert plan.render == {"width": 1280, "height": 720}


def test_build_plan_rejects_empty_command():
    ctx, caps, profile = _setup()
    with pytest.raises(ValueError):
        build_plan(ctx, profile, [], caps)


def test_build_plan_rejects_bad_resolution():
    ctx, caps, profile = _setup()
    with pytest.raises(ResolutionError):
        build_plan(ctx, profile, ["vkcube"], caps, render="999x501")


def test_build_plan_native_uses_display():
    ctx, caps, profile = _setup()
    plan = build_plan(ctx, profile, ["vkcube"], caps, render="native", use_gamescope=False)
    assert plan.render == {"width": 1920, "height": 1080}
