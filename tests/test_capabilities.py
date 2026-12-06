from __future__ import annotations

from unittest.mock import patch

from gpuforge.capabilities.registry import (
    build,
    env_for,
    recommended_ids,
    recommended_profile,
    summary,
)
from gpuforge.core.schema import GpuInfo
from tests.helpers import fake_lsfg, make_context


def _build(ctx):
    with patch("gpuforge.capabilities.registry.detect_lsfg", return_value=fake_lsfg(False)):
        return build(ctx)


def _by_id(caps):
    return {cap.spec.id: cap for cap in caps}


def test_intel_capabilities():
    ctx = make_context()
    caps = _build(ctx)
    by_id = _by_id(caps)
    assert by_id["intel.mesa_glthread"].supported
    assert by_id["intel.shader_cache"].supported
    assert by_id["intel.vk_present_immediate"].supported
    assert by_id["generic.gamemode"].supported
    assert by_id["generic.mangohud"].supported
    assert by_id["generic.proton_fsr"].supported
    assert not by_id["generic.gamescope_fsr"].supported
    assert not by_id["framegen.lsfg_vk"].supported
    assert "gamescope" in by_id["generic.gamescope_fsr"].reason


def test_intel_without_opengl():
    ctx = make_context(has_opengl=False)
    by_id = _by_id(_build(ctx))
    assert not by_id["intel.mesa_glthread"].supported
    assert by_id["intel.shader_cache"].supported


def test_nvidia_capabilities():
    gpu = GpuInfo(
        vendor="nvidia",
        name="NVIDIA GeForce 930MX",
        pci_id="10de:134e",
        driver="nvidia",
        integrated=False,
        vram_mb=2048,
    )
    ctx = make_context(vendor="nvidia", name=gpu.name, pci_id=gpu.pci_id, gpus=[gpu])
    by_id = _by_id(_build(ctx))
    assert by_id["nvidia.shader_cache"].supported
    assert by_id["nvidia.threaded_gl"].supported
    assert not by_id["nvidia.prime_offload"].supported
    assert "intel.mesa_glthread" not in by_id


def test_amd_capabilities():
    gpu = GpuInfo(
        vendor="amd",
        name="AMD Radeon Vega 8",
        pci_id="1002:15d8",
        driver="amdgpu",
        integrated=True,
    )
    ctx = make_context(vendor="amd", name=gpu.name, pci_id=gpu.pci_id, gpus=[gpu])
    by_id = _by_id(_build(ctx))
    assert by_id["amd.mesa_glthread"].supported
    assert by_id["amd.radv"].supported
    assert "nvidia.shader_cache" not in by_id


def test_unknown_gpu_gets_generic_only():
    gpu = GpuInfo(vendor="unknown", name="Mystery GPU", pci_id="ffff:ffff")
    ctx = make_context(vendor="unknown", name=gpu.name, pci_id=gpu.pci_id, gpus=[gpu])
    caps = _build(ctx)
    by_id = _by_id(caps)
    assert by_id["generic.gamemode"].supported
    assert not any(cap.supported for cap in caps if cap.spec.vendor in ("intel", "amd", "nvidia"))


def test_missing_tools_disable_wrappers():
    ctx = make_context(tools={"gamemoderun": False, "mangohud": False, "steam": False})
    with patch("shutil.which", return_value=None):
        by_id = _by_id(_build(ctx))
    assert not by_id["generic.gamemode"].supported
    assert not by_id["generic.mangohud"].supported
    assert not by_id["generic.proton_fsr"].supported


def test_anti_lag_requires_layer():
    ctx = make_context(layers=["VK_LAYER_MESA_anti_lag"])
    by_id = _by_id(_build(ctx))
    assert by_id["generic.anti_lag"].supported


def test_framegen_reports_unsupported_when_missing():
    ctx = make_context()
    caps = _build(ctx)
    cap = _by_id(caps)["framegen.lsfg_vk"]
    assert not cap.supported
    assert "unavailable" in cap.reason.lower()


def test_framegen_reports_supported_when_present():
    ctx = make_context()
    with patch("gpuforge.capabilities.registry.detect_lsfg", return_value=fake_lsfg(True)):
        cap = _by_id(build(ctx))["framegen.lsfg_vk"]
    assert cap.supported


def test_recommended_profile_excludes_experimental_and_benchmark_only():
    ctx = make_context()
    caps = _build(ctx)
    profile = recommended_profile(ctx, caps)
    assert "intel.mesa_glthread" in profile["optimisations"]
    assert "intel.vk_present_immediate" not in profile["optimisations"]
    assert "generic.vblank_off" not in profile["optimisations"]
    assert profile["env"]["MESA_SHADER_CACHE_MAX_SIZE"] == "4G"


def test_env_for_respects_support_and_experimental():
    ctx = make_context()
    caps = _build(ctx)
    profile = {"optimisations": ["intel.vk_present_immediate", "intel.shader_cache"]}
    plain = env_for(profile, caps)
    assert "MESA_VK_WSI_PRESENT_MODE" not in plain
    assert plain["MESA_SHADER_CACHE_MAX_SIZE"] == "4G"
    experimental = env_for(profile, caps, include_experimental=True)
    assert experimental["MESA_VK_WSI_PRESENT_MODE"] == "immediate"


def test_summary_counts():
    ctx = make_context()
    result = summary(_build(ctx))
    assert result["total"] == result["supported"] + result["unsupported"]
    assert result["total"] >= 10


def test_recommended_ids_are_unique():
    ctx = make_context()
    caps = _build(ctx)
    ids = recommended_ids(ctx, caps)
    assert len(ids) == len(set(ids))
