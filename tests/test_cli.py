from __future__ import annotations

import json

import pytest

from gpuforge.cli.main import main
from tests.helpers import fake_lsfg, make_context


@pytest.fixture
def ctx(monkeypatch):
    context = make_context()
    monkeypatch.setattr("gpuforge.cli.main._load_context", lambda fast=False: context)
    monkeypatch.setattr(
        "gpuforge.capabilities.registry.detect_lsfg", lambda: fake_lsfg(False)
    )
    return context


def test_hardware_json(ctx, capsys):
    assert main(["hardware", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["gpus"][0]["vendor"] == "intel"
    assert data["display"]["width"] == 1920


def test_capabilities_json(ctx, capsys):
    assert main(["capabilities", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["summary"]["supported"] > 0
    assert any(item["id"] == "intel.shader_cache" for item in data["items"])


def test_optimise_json(ctx, capsys):
    assert main(["optimise", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["preset"] == "performance"
    assert data["resolution"] == "960x540"


def test_launch_dry_run(ctx, capsys):
    assert main(["launch", "--dry-run", "--", "vkcube"]) == 0
    output = capsys.readouterr().out
    assert "Launch plan" in output
    assert "gamemoderun" in output


def test_launch_requires_command(ctx):
    assert main(["launch", "--dry-run"]) == 2


def test_profiles_json(ctx, capsys):
    assert main(["profiles", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert any(game["id"] == "gta4" for game in data)


def test_memory_json(ctx, capsys):
    assert main(["memory", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert "ram_total_mb" in data


def test_report_json(ctx, capsys):
    assert main(["report", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["hardware"]["system"]["cpu_model"]
    assert data["recommended_profile"]["preset"]


def test_framegen_status_json(ctx, capsys):
    assert main(["framegen", "status", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["available"] is False


def test_framegen_test_unavailable(ctx):
    assert main(["framegen", "test", "--", "vkcube"]) == 2


def test_cache_inspect_json(ctx, capsys):
    assert main(["cache", "inspect", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert isinstance(data, list)


def test_matrix(ctx, capsys):
    assert main(["matrix"]) == 0
    assert "INTEL" in capsys.readouterr().out


def test_dashboard_json(ctx, capsys):
    assert main(["dashboard", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["gpu"]["vendor"] == "intel"
    assert data["recommended"]["preset"] == "performance"


def test_wizard(ctx, capsys):
    assert main([]) == 0
    assert "first-run" in capsys.readouterr().out


def test_install_json(ctx, capsys):
    assert main(["install", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert "missing_tools" in data


def test_unknown_arguments_exit_2():
    with pytest.raises(SystemExit) as exc:
        main(["not-a-command"])
    assert exc.value.code == 2


def test_compare_cli(ctx, tmp_path, capsys):
    before = tmp_path / "before.json"
    after = tmp_path / "after.json"
    before.write_text(json.dumps({"metrics": {"avg_fps": 30, "one_percent_low_fps": 20}}))
    after.write_text(json.dumps({"metrics": {"avg_fps": 60, "one_percent_low_fps": 40}}))
    assert main(["compare", str(before), str(after), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["winner"] == "after"


def test_restore_requires_confirmation(ctx, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    assert main(["restore", "--json"]) == 2
