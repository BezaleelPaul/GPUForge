#!/usr/bin/env bash
# Full local verification: syntax, lint, tests and CLI smoke tests.
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

echo "== compile =="
python3 -m compileall -q gpuforge adapters tests

echo "== ruff =="
if command -v ruff >/dev/null 2>&1; then
  ruff check gpuforge adapters tests
else
  echo "ruff not installed; skipping"
fi

echo "== pytest =="
python3 -m pytest -q

echo "== CLI smoke =="
python3 -m gpuforge doctor --fast --json >/dev/null
python3 -m gpuforge hardware --fast --json >/dev/null
python3 -m gpuforge capabilities --fast --json >/dev/null
python3 -m gpuforge profiles --json >/dev/null
python3 -m gpuforge launch --dry-run --render 960x540 -- vkcube >/dev/null
python3 -m gpuforge report --json >/dev/null
echo "OK"
