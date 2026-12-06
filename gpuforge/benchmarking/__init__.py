"""Benchmarking: MangoHud parsing, execution and comparison."""

from gpuforge.benchmarking.compare import compare, compare_files, format_comparison, score
from gpuforge.benchmarking.mangohud import (
    BenchmarkResult,
    find_logs,
    parse_csv_file,
    parse_csv_text,
)
from gpuforge.benchmarking.runner import RunResult, run_benchmark
from gpuforge.benchmarking.stats import low_fps, mean, percentile, stdev, summarize

__all__ = [
    "BenchmarkResult",
    "RunResult",
    "compare",
    "compare_files",
    "find_logs",
    "format_comparison",
    "low_fps",
    "mean",
    "parse_csv_file",
    "parse_csv_text",
    "percentile",
    "run_benchmark",
    "score",
    "stdev",
    "summarize",
]
