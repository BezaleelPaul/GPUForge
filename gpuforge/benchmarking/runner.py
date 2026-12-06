"""Run a command under MangoHud logging and parse the result."""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from gpuforge.benchmarking.mangohud import (
    BenchmarkResult,
    find_logs,
    parse_csv_file,
    slug_for_label,
)
from gpuforge.core import paths
from gpuforge.core.util import run, write_json


@dataclass
class RunResult:
    ok: bool
    label: str
    command: list[str]
    output_dir: str
    result_file: str | None = None
    log_file: str | None = None
    result: BenchmarkResult | None = None
    returncode: int = 0
    timed_out: bool = False
    reason: str = ""
    stdout: str = ""
    stderr: str = ""
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["result"] = self.result.to_dict() if self.result else None
        return data


def _config(output_dir: Path, duration: int) -> str:
    return ",".join(
        [
            f"output_folder={output_dir}",
            "autostart_log=1",
            "log_interval=200",
            f"log_duration={int(duration)}",
        ]
    )


def run_benchmark(
    argv: list[str],
    duration: int = 30,
    output_dir: str | Path | None = None,
    label: str = "",
    env_extra: dict[str, str] | None = None,
    wrapper: str | None = None,
) -> RunResult:
    """Run ``argv`` under MangoHud and return parsed metrics.

    MangoHud logging works for Vulkan applications.  OpenGL logging is not
    available in every MangoHud build; when no CSV appears the result is marked
    failed with an explicit reason instead of inventing numbers.
    """
    if not argv:
        raise ValueError("no benchmark command supplied")
    if duration < 1:
        raise ValueError("duration must be at least 1 second")

    label = label or Path(argv[0]).name
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    out_dir = Path(output_dir) if output_dir else paths.benchmark_dir() / f"{timestamp}-{slug_for_label(label)}"
    out_dir.mkdir(parents=True, exist_ok=True)

    env = dict(env_extra or {})
    env.setdefault("MANGOHUD", "1")
    env["MANGOHUD_CONFIG"] = _config(out_dir, duration)

    command = ([wrapper] if wrapper else []) + list(argv)
    # Give the app a little time to initialise, then stop it ourselves.
    result = run(command, timeout=duration + 15, env=env)

    logs = find_logs(out_dir)
    notes: list[str] = []
    if not logs:
        reason = (
            "MangoHud produced no CSV. Its OpenGL logging is unavailable in this "
            "build; use a Vulkan title/application, or run `mangohud <command>` and "
            "capture FPS another way."
        )
        return RunResult(
            ok=False,
            label=label,
            command=command,
            output_dir=str(out_dir),
            returncode=result.returncode,
            timed_out=result.timed_out,
            reason=reason,
            stdout=result.stdout[-4000:],
            stderr=result.stderr[-4000:],
            notes=notes,
        )

    log_file = logs[0]
    parsed = parse_csv_file(log_file, label=label)
    if result.timed_out:
        notes.append("The process was stopped after the requested duration.")
    payload = {
        "schema_version": 1,
        "label": label,
        "command": command,
        "duration_seconds": duration,
        "output_dir": str(out_dir),
        "log_file": str(log_file),
        "returncode": result.returncode,
        "timed_out": result.timed_out,
        "notes": notes,
        "result": parsed.to_dict(),
    }
    result_file = write_json(out_dir / f"result-{slug_for_label(label)}.json", payload)
    return RunResult(
        ok=True,
        label=label,
        command=command,
        output_dir=str(out_dir),
        result_file=str(result_file),
        log_file=str(log_file),
        result=parsed,
        returncode=result.returncode,
        timed_out=result.timed_out,
        reason="",
        stdout=result.stdout[-4000:],
        stderr=result.stderr[-4000:],
        notes=notes,
    )
