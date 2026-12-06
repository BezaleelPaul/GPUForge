# Test results

Verified on the development machine (Ubuntu 26.04, Python 3.14.4).

## Commands

```bash
cd GPUForge
export PYTHONPATH=.
python3 -m compileall -q gpuforge adapters tests
ruff check gpuforge adapters tests
python3 -m pytest -q
```

## Results

| Check | Result |
|-------|--------|
| `compileall` | OK |
| `ruff check` | **All checks passed** |
| `pytest` | **90 passed** |
| CLI smoke (`scripts/run-tests.sh`) | OK |

## Coverage areas

- Resolution parsing, validation, aspect-preserving presets, native/custom.
- lspci, glxinfo, Vulkan summary/layers/extensions, xrandr, meminfo parsers.
- Intel, AMD, NVIDIA and unknown-GPU capability decisions.
- Missing-tool handling (GameMode, MangoHud, Gamescope, Steam, LSFG-VK).
- Recommendation filtering (no experimental or benchmark-only defaults).
- Profile loading, aliases, overrides, validation, Steam VDF/manifest parsing.
- Launch-plan wrapper ordering, FSR arguments, invalid commands/resolutions.
- MangoHud CSV parsing, summaries, statistics, comparison, runner failure paths.
- FSR planning and strength validation.
- Memory recommendations.
- Journal/restore safety (refuses without confirmation).
- CLI JSON output for hardware, capabilities, optimise, profiles, memory,
  report, framegen, cache, install, compare, matrix, dashboard and the first-run
  wizard.
- Unknown arguments exit with code 2.

## Reproduce

```bash
./scripts/run-tests.sh
```
