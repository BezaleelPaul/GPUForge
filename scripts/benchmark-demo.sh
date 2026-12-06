#!/usr/bin/env bash
# Synthetic benchmark demonstration using vkcube (not a game).
# This validates the MangoHud CSV pipeline and comparison logic on this machine.
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

STAMP=$(date +%Y%m%d-%H%M%S)
OUT="${1:-/tmp/gpuforge-demo-$STAMP}"
mkdir -p "$OUT/baseline" "$OUT/immediate"

echo "This is a synthetic vkcube benchmark, not a game."
python3 -m gpuforge benchmark --duration 6 --label vkcube-baseline \
  --output "$OUT/baseline" -- vkcube --c 600
python3 -m gpuforge benchmark --duration 6 --label vkcube-immediate \
  --output "$OUT/immediate" --env MESA_VK_WSI_PRESENT_MODE=immediate -- vkcube --c 900

python3 -m gpuforge compare \
  "$OUT/baseline/result-vkcube-baseline.json" \
  "$OUT/immediate/result-vkcube-immediate.json"
