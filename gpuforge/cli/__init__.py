"""Command-line interface package.

Keep this module free of re-exports so ``gpuforge.cli.main`` always resolves to
the submodule (important for monkeypatching and ``python -m``).
"""
