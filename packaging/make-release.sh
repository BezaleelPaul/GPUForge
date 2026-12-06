#!/usr/bin/env bash
# Build a clean source release ZIP.
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
VERSION=$(python3 -c "import gpuforge; print(gpuforge.__version__)")
mkdir -p dist
ARCHIVE="dist/GPUForge-${VERSION}.zip"
rm -f "$ARCHIVE"
zip -r "$ARCHIVE" . \
  -x '.git/*' '*/__pycache__/*' '__pycache__/*' '*.pyc' \
     '.pytest_cache/*' '.ruff_cache/*' 'dist/*' \
     '*.egg-info/*'
echo "Built $ARCHIVE"
unzip -l "$ARCHIVE" | tail -3
