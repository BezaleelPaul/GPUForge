"""Capability registry: which optimisations are genuinely available."""

from __future__ import annotations

import shutil
from collections.abc import Callable
from dataclasses import asdict, dataclass

from adapters import generic, get_adapter
from adapters.base import OptimizationSpec
from gpuforge.capabilities.context import Context
from gpuforge.framegen.lsfg import detect_lsfg


@dataclass
class Capability:
    spec: OptimizationSpec
    supported: bool
    reason: str

    def to_dict(self) -> dict:
        data = asdict(self.spec)
        data["env"] = dict(self.spec.env)
        data["command_prefix"] = list(self.spec.command_prefix)
        data["requires"] = list(self.spec.requires)
        data["supported"] = self.supported
        data["reason"] = self.reason
        return data


def _vendor_is(ctx: Context, vendor: str) -> tuple[bool, str]:
    vendors = ctx.gpu_vendors()
    if vendor in vendors:
        return True, f"{vendor} GPU detected"
    return False, f"requires an {vendor} GPU (detected: {', '.join(sorted(vendors)) or 'none'})"


def _check_intel_gl(ctx: Context) -> tuple[bool, str]:
    ok, reason = _vendor_is(ctx, "intel")
    if not ok:
        return ok, reason
    if not ctx.has_opengl():
        return False, "no OpenGL renderer detected"
    if not ctx.is_mesa():
        return False, "Mesa OpenGL driver not detected"
    return True, "Intel GPU + Mesa OpenGL detected"


def _check_intel_shader(ctx: Context) -> tuple[bool, str]:
    ok, reason = _vendor_is(ctx, "intel")
    if not ok:
        return ok, reason
    if not ctx.is_mesa():
        return False, "Mesa driver not detected"
    return True, "Intel GPU + Mesa driver detected"


def _check_intel_vulkan(ctx: Context) -> tuple[bool, str]:
    ok, reason = _vendor_is(ctx, "intel")
    if not ok:
        return ok, reason
    if not ctx.has_vulkan():
        return False, "no Vulkan device detected"
    return True, "Intel Vulkan (ANV) detected"


def _check_amd(ctx: Context) -> tuple[bool, str]:
    return _vendor_is(ctx, "amd")


def _check_nvidia(ctx: Context) -> tuple[bool, str]:
    return _vendor_is(ctx, "nvidia")


def _check_nvidia_prime(ctx: Context) -> tuple[bool, str]:
    ok, reason = _vendor_is(ctx, "nvidia")
    if not ok:
        return ok, reason
    if len(ctx.report.gpus) < 2:
        return False, "no hybrid/second GPU detected for PRIME offload"
    return True, "NVIDIA GPU + second GPU detected"


def _check_gamemode(ctx: Context) -> tuple[bool, str]:
    if ctx.has_tool("gamemoderun"):
        return True, "gamemoderun found"
    return False, "gamemoderun is not installed (apt install gamemode)"


def _check_mangohud(ctx: Context) -> tuple[bool, str]:
    if ctx.has_tool("mangohud"):
        return True, "mangohud found"
    return False, "mangohud is not installed (apt install mangohud)"


def _check_proton_fsr(ctx: Context) -> tuple[bool, str]:
    if ctx.has_tool("steam"):
        return True, "Steam found; FSR applies to Proton titles"
    if shutil.which("wine"):
        return True, "Wine found; FSR applies to Wine titles"
    return False, "Steam/Wine not found"


def _check_gamescope(ctx: Context) -> tuple[bool, str]:
    if ctx.has_tool("gamescope"):
        return True, "gamescope found"
    return False, "gamescope is not installed (apt install gamescope)"


def _check_anti_lag(ctx: Context) -> tuple[bool, str]:
    if "VK_LAYER_MESA_anti_lag" in ctx.vulkan_layers:
        return True, "VK_LAYER_MESA_anti_lag is available"
    return False, "VK_LAYER_MESA_anti_lag not found"


def _check_vblank(ctx: Context) -> tuple[bool, str]:
    if ctx.has_opengl():
        return True, "OpenGL renderer detected"
    return False, "no OpenGL renderer detected"


def _check_lsfg(ctx: Context) -> tuple[bool, str]:
    status = detect_lsfg()
    return status.available, status.reason


_CHECKS: dict[str, Callable[[Context], tuple[bool, str]]] = {
    "intel.mesa_glthread": _check_intel_gl,
    "intel.shader_cache": _check_intel_shader,
    "intel.vk_present_immediate": _check_intel_vulkan,
    "intel.anv_queue_thread": _check_intel_vulkan,
    "amd.mesa_glthread": _check_amd,
    "amd.radv": _check_amd,
    "amd.vk_present_immediate": _check_amd,
    "nvidia.shader_cache": _check_nvidia,
    "nvidia.threaded_gl": _check_nvidia,
    "nvidia.prime_offload": _check_nvidia_prime,
    "nvidia.nvapi": _check_nvidia,
    "generic.gamemode": _check_gamemode,
    "generic.mangohud": _check_mangohud,
    "generic.proton_fsr": _check_proton_fsr,
    "generic.gamescope_fsr": _check_gamescope,
    "generic.anti_lag": _check_anti_lag,
    "generic.vblank_off": _check_vblank,
    "framegen.lsfg_vk": _check_lsfg,
}


def build(ctx: Context) -> list[Capability]:
    """Return every known optimisation with a support decision for this machine."""
    specs: list[OptimizationSpec] = []
    seen: set[str] = set()
    for vendor in sorted(ctx.gpu_vendors()):
        for spec in get_adapter(vendor).SPECS:
            if spec.id not in seen:
                specs.append(spec)
                seen.add(spec.id)
    for spec in generic.adapter.SPECS:
        if spec.id not in seen:
            specs.append(spec)
            seen.add(spec.id)
    # Framegen is also exposed by the generic adapter; keep one entry only.
    capabilities: list[Capability] = []
    for spec in specs:
        check = _CHECKS.get(spec.id)
        if check is None:
            capabilities.append(Capability(spec, False, "no support check registered"))
            continue
        try:
            supported, reason = check(ctx)
        except Exception as exc:  # noqa: BLE001 - a detector must never crash the CLI
            supported, reason = False, f"check failed: {exc}"
        capabilities.append(Capability(spec, supported, reason))
    return capabilities


def capability_map(caps: list[Capability]) -> dict[str, Capability]:
    return {cap.spec.id: cap for cap in caps}


def recommended_ids(ctx: Context, caps: list[Capability]) -> list[str]:
    """Safe, non-experimental optimisations for the detected primary GPU."""
    wanted = ["generic.gamemode"]
    vendor = ctx.gpu.vendor if ctx.gpu else "generic"
    if vendor == "intel":
        wanted += ["intel.shader_cache", "intel.mesa_glthread"]
    elif vendor == "amd":
        wanted += ["amd.mesa_glthread", "amd.radv"]
    elif vendor == "nvidia":
        wanted += ["nvidia.shader_cache", "nvidia.threaded_gl"]
    if ctx.has_tool("steam") or shutil.which("wine"):
        wanted.append("generic.proton_fsr")
    if ctx.has_tool("gamescope"):
        wanted.append("generic.gamescope_fsr")
    wanted.append("generic.mangohud")

    by_id = capability_map(caps)
    result: list[str] = []
    for item in wanted:
        cap = by_id.get(item)
        if cap and cap.supported and not cap.spec.experimental and not cap.spec.benchmark_only:
            result.append(item)
    return list(dict.fromkeys(result))


def env_for(profile: dict, caps: list[Capability], include_experimental: bool = False) -> dict[str, str]:
    by_id = capability_map(caps)
    env: dict[str, str] = {}
    for opt_id in profile.get("optimisations", []):
        cap = by_id.get(opt_id)
        if not cap or not cap.supported:
            continue
        if cap.spec.benchmark_only:
            continue
        if cap.spec.experimental and not include_experimental:
            continue
        env.update(cap.spec.env)
    env.update({str(key): str(value) for key, value in profile.get("env", {}).items()})
    return env


def recommended_profile(ctx: Context, caps: list[Capability] | None = None) -> dict:
    caps = caps if caps is not None else build(ctx)
    vendor = ctx.gpu.vendor if ctx.gpu else "generic"
    adapter = get_adapter(vendor)
    profile = dict(adapter.recommended_profile(ctx.report))
    ids = recommended_ids(ctx, caps)
    profile["vendor"] = vendor
    profile["optimisations"] = ids
    profile["env"] = env_for(profile, caps)
    profile["capabilities"] = {
        "supported": [cap.spec.id for cap in caps if cap.supported],
        "unsupported": [cap.spec.id for cap in caps if not cap.supported],
    }
    return profile


def summary(caps: list[Capability]) -> dict[str, int]:
    return {
        "total": len(caps),
        "supported": sum(1 for cap in caps if cap.supported),
        "unsupported": sum(1 for cap in caps if not cap.supported),
        "experimental_supported": sum(
            1 for cap in caps if cap.supported and cap.spec.experimental
        ),
    }
