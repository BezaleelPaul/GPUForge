from __future__ import annotations

import json

import pytest

from gpuforge.benchmarking.compare import compare, compare_files
from gpuforge.benchmarking.mangohud import (
    find_logs,
    parse_csv_text,
    parse_summary_file,
)
from gpuforge.benchmarking.runner import run_benchmark
from gpuforge.benchmarking.stats import low_fps, mean, percentile, stdev
from gpuforge.core.util import CommandResult

CSV = """\
os,cpu,gpu,ram,kernel,driver,cpuscheduler
Ubuntu 26.04 LTS,Intel Core i5-7300U,Intel HD Graphics 620,8004500,7.0.0-44-generic,,powersave
fps,frametime,cpu_load,gpu_load,cpu_temp,ram_used,swap_used
60.0,16.66,10.0,0.0,45.0,4.8,0.1
30.0,33.33,20.0,0.0,46.0,4.9,0.1
60.0,16.66,10.0,0.0,45.0,4.8,0.1
50.0,20.00,15.0,0.0,46.0,4.9,0.1
"""


def test_parse_csv_text():
    result = parse_csv_text(CSV, label="test", source="mem")
    metrics = result.metrics
    assert metrics["samples"] == 4
    assert metrics["avg_fps"] == pytest.approx(50.0)
    assert metrics["min_fps"] == 30.0
    assert metrics["max_fps"] == 60.0
    assert metrics["one_percent_low_fps"] == 30.0
    assert metrics["cpu_load_avg"] == pytest.approx(13.75)
    assert result.environment["gpu"] == "Intel HD Graphics 620"
    assert result.real_fps is True
    assert result.generated_fps is False


def test_parse_csv_rejects_garbage():
    with pytest.raises(ValueError):
        parse_csv_text("hello,world\n1,2\n")


def test_find_logs_excludes_summary(tmp_path):
    (tmp_path / "game_1.csv").write_text(CSV)
    (tmp_path / "game_1_summary.csv").write_text("a,b\n1,2\n")
    logs = find_logs(tmp_path)
    assert [path.name for path in logs] == ["game_1.csv"]


def test_parse_summary(tmp_path):
    path = tmp_path / "x_summary.csv"
    path.write_text("Average FPS,1% Min FPS\n60,50\n")
    data = parse_summary_file(path)
    assert data["Average FPS"] == "60"
    assert data["1% Min FPS"] == "50"


def test_stats_helpers():
    assert mean([1, 2, 3]) == 2
    assert stdev([1]) == 0
    assert percentile([1, 2, 3, 4], 50) == pytest.approx(2.5)
    assert low_fps([10, 20, 30, 40], 0.25) == pytest.approx(10)
    assert low_fps([], 0.01) is None


def test_compare():
    before = {"label": "a", "metrics": {"avg_fps": 40, "one_percent_low_fps": 20, "frametime_consistency": 0.2}}
    after = {"label": "b", "metrics": {"avg_fps": 50, "one_percent_low_fps": 30, "frametime_consistency": 0.1}}
    result = compare(before, after)
    assert result["winner"] == "after"
    fps_row = next(row for row in result["metrics"] if row["metric"] == "avg_fps")
    assert fps_row["delta"] == 10
    assert fps_row["delta_percent"] == pytest.approx(25.0)


def test_compare_files(tmp_path):
    before = tmp_path / "before.json"
    after = tmp_path / "after.json"
    before.write_text(json.dumps({"metrics": {"avg_fps": 30}}))
    after.write_text(json.dumps({"result": {"metrics": {"avg_fps": 60}}}))
    result = compare_files(before, after)
    assert result["winner"] == "after"


def test_runner_reports_missing_mangohud_log(tmp_path, monkeypatch):
    def fake_run(argv, timeout=10, env=None, cwd=None):
        return CommandResult(argv, 0, "", "")

    monkeypatch.setattr("gpuforge.benchmarking.runner.run", fake_run)
    result = run_benchmark(["vkcube"], duration=1, output_dir=tmp_path, label="x")
    assert not result.ok
    assert "no CSV" in result.reason


def test_runner_parses_written_log(tmp_path, monkeypatch):
    def fake_run(argv, timeout=10, env=None, cwd=None):
        (tmp_path / "game.csv").write_text(CSV)
        return CommandResult(argv, 0, "", "")

    monkeypatch.setattr("gpuforge.benchmarking.runner.run", fake_run)
    result = run_benchmark(["vkcube"], duration=1, output_dir=tmp_path, label="x")
    assert result.ok
    assert result.result.metrics["avg_fps"] == pytest.approx(50.0)
    assert result.result_file
