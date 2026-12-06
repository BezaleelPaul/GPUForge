"""Allow ``python -m gpuforge``."""

from __future__ import annotations

import sys

from gpuforge.cli.main import main

if __name__ == "__main__":
    sys.exit(main())
