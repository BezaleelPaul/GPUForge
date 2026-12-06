#!/usr/bin/env bash
# Install GPUForge for the current user. No root, no system files, no services.
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
TARGET="$BIN_DIR/gpuforge"

mkdir -p "$BIN_DIR"
cat > "$TARGET" <<EOF
#!/usr/bin/env sh
PYTHONPATH="$ROOT\${PYTHONPATH:+:\$PYTHONPATH}" exec python3 -m gpuforge "\$@"
EOF
chmod +x "$TARGET"

python3 -m compileall -q "$ROOT/gpuforge" "$ROOT/adapters"

echo "Installed: $TARGET"
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) echo "WARNING: $BIN_DIR is not in PATH. Add this to your shell profile:"
     echo "  export PATH=\"$BIN_DIR:\$PATH\"" ;;
esac

echo
echo "Next:"
echo "  gpuforge doctor"
echo "  gpuforge hardware"
echo "  gpuforge optimise --write"
echo
echo "Uninstall with: $ROOT/scripts/uninstall.sh"
