#!/usr/bin/env bash
# Remove the per-user GPUForge launcher. With --purge, also remove generated
# profiles/state. Never touches games, drivers or system configuration.
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
TARGET="$BIN_DIR/gpuforge"

if [ -f "$TARGET" ] && grep -q "gpuforge" "$TARGET" 2>/dev/null; then
  rm -f "$TARGET"
  echo "Removed launcher: $TARGET"
else
  echo "No GPUForge launcher found at $TARGET"
fi

if [ "${1:-}" = "--purge" ]; then
  CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}/gpuforge"
  STATE="${XDG_STATE_HOME:-$HOME/.local/state}/gpuforge"
  CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/gpuforge"
  rm -rf "$CONFIG" "$STATE" "$CACHE"
  echo "Removed generated config/state/cache."
else
  echo "Generated profiles kept. Use --purge to remove them."
fi

echo "System files, drivers and games were not modified."
