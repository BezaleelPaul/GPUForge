from __future__ import annotations

import pytest

from gpuforge.safety.journal import RestoreError, entries, latest, record, restore


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    yield


def test_record_and_read():
    record("test", {"value": 1})
    record("test2", {"value": 2})
    items = entries()
    assert len(items) == 2
    assert items[0]["action"] == "test"
    assert items[0]["system_modified"] is False
    assert latest(1)[0]["action"] == "test2"


def test_restore_requires_confirmation():
    with pytest.raises(RestoreError):
        restore(confirm=False)


def test_restore_removes_generated_profiles(tmp_path):
    from gpuforge.core import paths

    paths.ensure_dirs()
    paths.profile_path().write_text("{}")
    (paths.config_dir() / "profiles.json").write_text("{}")
    result = restore(confirm=True)
    assert len(result["removed"]) == 2
    assert not paths.profile_path().exists()
    assert "system files" in result["note"]
