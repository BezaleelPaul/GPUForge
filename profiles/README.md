# Profiles

GPUForge keeps user profiles in:

```
~/.config/gpuforge/profiles.json
```

This directory is for exporting or sharing profiles. Built-in starting points
live in `gpuforge/profiles/builtin/games.json` and are loaded read-only.

Create or update a profile:

```bash
gpuforge profiles --create "Grand Theft Auto IV"
```

`launch` and `benchmark` automatically use a saved profile when one exists, so
edits to `~/.config/gpuforge/profiles.json` take effect on the next run.

Profiles only control render resolution, FSR, GameMode, MangoHud, Gamescope and
process environment variables. In-game graphics settings remain yours.
