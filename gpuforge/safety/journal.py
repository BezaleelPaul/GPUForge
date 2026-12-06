"""Change journal and restore support.

GPUForge deliberately never edits drivers, kernel parameters or system files.
Everything it does is process-local, so "restore" means removing generated
profiles and showing how to stop passing environment variables.
"""

from __future__ import annotations

from pathlib import Path

from gpuforge.core import paths
from gpuforge.core.util import append_jsonl, now_iso, read_jsonl


class RestoreError(RuntimeError):
    pass


def record(action: str, details: dict | None = None) -> None:
    append_jsonl(
        paths.journal_path(),
        {
            "timestamp": now_iso(),
            "action": action,
            "details": details or {},
            "system_modified": False,
        },
    )


def entries() -> list[dict]:
    return read_jsonl(paths.journal_path())


def latest(count: int = 10) -> list[dict]:
    return entries()[-count:]


def restore(confirm: bool = False) -> dict:
    """Remove GPUForge-generated configuration. Never touches game or system files."""
    if not confirm:
        raise RestoreError("refusing to restore without explicit confirmation (--yes)")
    removed: list[str] = []
    candidates = [
        paths.profile_path(),
        paths.config_dir() / "profiles.json",
        paths.config_dir() / "recommended.json",
    ]
    for candidate in candidates:
        if candidate.exists():
            try:
                candidate.unlink()
                removed.append(str(candidate))
            except OSError:
                continue
    record("restore", {"removed": removed})
    return {
        "removed": removed,
        "note": (
            "Profiles removed. No system files were changed. Unset any GPUForge "
            "environment variables in your shell or launch options."
        ),
    }


def journal_path() -> Path:
    return paths.journal_path()
