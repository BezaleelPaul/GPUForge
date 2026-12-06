"""Shared types for vendor adapters."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class OptimizationSpec:
    """A single, reversible optimisation.

    ``env`` is applied to the game process only.  ``command_prefix`` is used by
    the launch builder for wrapper tools such as ``gamemoderun`` and MangoHud.
    """

    id: str
    name: str
    category: str
    vendor: str
    description: str
    expected_benefit: str
    potential_cost: str
    risk: str = "low"
    env: dict[str, str] = field(default_factory=dict)
    command_prefix: tuple[str, ...] = ()
    requires: tuple[str, ...] = ()
    activation: str = "Process-local environment variable; no system files are modified."
    rollback: str = "Do not pass this environment variable / wrapper."
    benchmark_required: bool = True
    verified: bool = False
    experimental: bool = False
    benchmark_only: bool = False
