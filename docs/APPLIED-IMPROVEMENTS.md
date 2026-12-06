# Applied improvements (2026-12-01)

Changes made to this Dell Latitude 5480 to improve performance, stability and
thermals. Everything is reversible; no drivers, firmware or kernel images were
replaced.

## Installed

| Package | Version | Why |
|---------|---------|-----|
| `gamescope` | 3.16.20 | Lower internal resolution + FSR 1.0 upscaling (biggest software FPS gain) |
| `vkbasalt` | 0.3.2 | CAS sharpening to recover detail lost to FSR (opt-in) |
| `irqbalance` | 1.9.4 | Spread interrupts across the 4 threads |

## GPUForge bug fixed

The Gamescope launch command was wrong:

- it used `-r 960x540` for render resolution, but `-r` is **refresh rate**;
- it did not pass the Wayland backend flags required by nested Gamescope.

Correct command now generated:

```bash
gamemoderun gamescope --backend wayland --expose-wayland \
  -W 1920 -H 1080 -w 960 -h 540 -F fsr --fsr-sharpness 2 -f -- \
  mangohud <game>
```

`-w/-h` = render size, `-W/-H` = output size. Verified with `vkcube` and
`glxgears`; the full GameMode → Gamescope → MangoHud chain exits cleanly.

## Power profile: balanced

Measured with `glmark2 --off-screen -b 'terrain:duration=5'`, alternating
profiles:

| Profile | Terrain FPS runs | CPU | Fan |
|---------|------------------|-----|-----|
| performance | 78, 75, 75 | ~3.4–3.5 GHz | 4720–5401 RPM |
| balanced | 91, 84, 90 | ~2.9–3.5 GHz | 4714–4731 RPM |

Balanced was **~13–20% faster on the iGPU terrain scene** and ran the fan lower.
This is one scene, with background apps running; still, it is a real measured
difference. The default is now `balanced`. GameMode is configured **not** to
force `performance` because that was slower here.

## System tuning

- `vm.max_map_count = 1048576` — avoids crashes in some Proton/DX12 titles.
- `irqbalance` started and enabled.
- MangoHud config written to `~/.config/MangoHud/MangoHud.conf`.
- vkBasalt CAS config written to `~/.config/vkBasalt/vkBasalt.conf`.
  Enable per game with `ENABLE_VKBASALT=1`.
- GameMode config written to `~/.config/gamemode.ini`.

## Disabled (dead or unused here)

| Service | Reason |
|---------|--------|
| `bluetooth.service` | controller is soft-blocked; firmware load fails every boot |
| `blueman-mechanism` / blueman applet | no working Bluetooth adapter |
| `ModemManager` | `mmcli -L` reports no modems |
| `ubuntu-fan` | unused Ubuntu Fan networking service |
| `osspd` | legacy OSS proxy |
| `cpupower-gui` / helper | conflicts with power-profiles-daemon |
| `motd-news.timer` | unnecessary network call at login |
| stale `snap.firmware-updater` user units | the snap is not installed |

Re-enable Bluetooth later with:

```bash
sudo systemctl enable --now bluetooth
rm ~/.config/autostart/blueman.desktop
```

## Cleanup

- `apt clean`
- removed old coredumps and `/var/crash` entries
- journal capped at 100 MiB

Freed ~188 MiB on `/`.

## Not done (and why)

- **Second 8 GB RAM stick** — hardware purchase; the single biggest upgrade
  (dual-channel, +20–40% iGPU in bandwidth-bound games, 16 GB total).
- **Move root from the USB enclosure to the internal NVMe** — high risk of data
  loss; the internal drive currently holds Windows.
- **Custom kernel / undervolt** — not worth the stability risk on a machine with
  a freeze history.
- **LSFG-VK frame generation** — not recommended on HD 620.

## Still needs one reboot

The earlier freeze fixes (`usb-storage.quirks=0bda:9210:u`,
`usbcore.autosuspend=-1`, `i915.enable_psr=0`, cleaned kernel command line)
activate on the next reboot.
