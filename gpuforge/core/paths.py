"""XDG-aware paths used by GPUForge.

Every path is resolved on each call so tests (and users) can redirect the
locations with the standard XDG environment variables.
"""

from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "gpuforge"


def _xdg(env_var: str, default_parts: tuple[str, ...]) -> Path:
    raw = os.environ.get(env_var)
    if raw:
        return Path(raw).expanduser()
    return Path.home().joinpath(*default_parts)


def config_dir() -> Path:
    return _xdg("XDG_CONFIG_HOME", (".config",)) / APP_NAME


def state_dir() -> Path:
    return _xdg("XDG_STATE_HOME", (".local", "state")) / APP_NAME


def cache_dir() -> Path:
    return _xdg("XDG_CACHE_HOME", (".cache",)) / APP_NAME


def data_dir() -> Path:
    return _xdg("XDG_DATA_HOME", (".local", "share")) / APP_NAME


def profile_path() -> Path:
    return config_dir() / "profile.json"


def journal_path() -> Path:
    return state_dir() / "journal.jsonl"


def benchmark_dir() -> Path:
    return state_dir() / "benchmarks"


def reports_dir() -> Path:
    return state_dir() / "reports"


def ensure_dirs() -> None:
    for directory in (config_dir(), state_dir(), cache_dir(), data_dir()):
        directory.mkdir(parents=True, exist_ok=True)
