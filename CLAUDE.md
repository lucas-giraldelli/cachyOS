# Project Instructions for AI Agents

This file provides instructions and context for AI coding agents working on this project.

## Session Completion

**When ending a work session**, you MUST complete ALL steps below. Work is NOT complete until `git push` succeeds.

**MANDATORY WORKFLOW:**

1. **Run quality gates** (if code changed) - Tests, linters, builds
2. **PUSH TO REMOTE** - This is MANDATORY:
   ```bash
   git pull --rebase
   git push
   git status  # MUST show "up to date with origin"
   ```
3. **Clean up** - Clear stashes, prune remote branches
4. **Verify** - All changes committed AND pushed
5. **Hand off** - Provide context for next session

**CRITICAL RULES:**
- Work is NOT complete until `git push` succeeds
- NEVER stop before pushing - that leaves work stranded locally
- NEVER say "ready to push when you are" - YOU must push
- If push fails, resolve and retry until it succeeds


## System Overview

### OS & Kernel
- **CachyOS Linux** (rolling release, Arch-based)
- Kernel: `7.2.2-1-cachyos` (pinned with the NVIDIA driver, see `MD/history/2026-10-10-nvidia-615-dpms-wake-deadlock.md`)
- AUR helper: `paru v2.1.0` — use `paru` instead of `pacman` for installs

### Hardware
| Component | Spec |
|-----------|------|
| CPU | AMD Ryzen 7 5800X3D (8c/16t) |
| Motherboard | ASUS PRIME B450M-GAMING/BR |
| RAM | 48 GB |
| GPU | NVIDIA RTX 4080 16GB — driver `610.57.04` (pinned in `IgnorePkg`) |
| Storage | NVMe Samsung 980 1TB (root+home), Kingston SSD 480GB, WD HDD 2TB |
| Monitor | Samsung Odyssey G60SD — 2560x1440 @ 360Hz via DP-2 |
| Mouse | Razer Naga Left-Handed Edition + vitvlkv Avalanche |

### Desktop Environment
- **Window Manager**: Hyprland `0.56.2` on **Wayland**
- Bar: `waybar`
- Launcher: `walker` (Alt+Space; `elephant` provides apps, calculator and clipboard history on Win+V; both run as systemd user services)
- Notifications: `mako`
- Terminal: `kitty` (Alt+T)
- Browsers: `zen-browser`, `chromium`
- Media: `vlc`
- Gaming: `steam`

### Applications
| App | Type | Details |
|-----|------|---------|
| WhatsApp | Chromium PWA | `--class=whatsapp`, `--app=https://web.whatsapp.com`, profile: `~/.config/chromium-personal`, extension: `~/.config/chromium-wa-ext`, desktop: `~/.local/share/applications/whatsapp.desktop`, pinned to workspace 7 |

### Wayland Rules
- **NEVER suggest `xinput`** — it doesn't work on Wayland/Hyprland
- Hyprland is configured in Lua: `~/.config/hypr/hyprland.lua` (0.57 dropped `.conf`, see `MD/history/2026-11-05-hyprland-lua-migration.md`)
- With a Lua config, `hyprctl dispatch` takes Lua (`hyprctl dispatch 'hl.dsp.submap("game")'`) and `hyprctl keyword` no longer works (use `hyprctl eval`)
- Validate config edits with `Hyprland --verify-config --config ~/.config/hypr/hyprland.lua`
- Mouse/input config lives in `hyprland.lua` under `hl.config({ input = { ... } })`
- Current mouse sensitivity: `-0.5` (range: -1.0 to 1.0)
- To change mouse speed: edit `sensitivity` in `hyprland.lua`, then `hyprctl reload`
- Per-device config: use `hl.device({ name = "...", sensitivity = ... })` in `hyprland.lua`

### Sensors & Temperatures
- Only `k10temp` (CPU) and `nvme` are exposed. **There are no fan RPM readings** — `nct6775` fails with
  `No such device` and `asus_wmi_sensors` loads but exposes nothing on this board. Don't chase it.
- Read **`Tccd1`** (real die temperature), not `Tctl`. `Tctl` is the boost-control value and runs
  deliberately pessimistic — it sits 7-10 °C above the actual die.
- Always judge temperatures as a **delta over room temperature**, not as absolute numbers. This machine
  lives in a room that can hit 38 °C, where a 78 °C `Tctl` idle reading is normal, not a fault.
- The 5800X3D's stacked cache makes it spike hard and fast under bursty load; its thermal cap is 90 °C.
- **Temperature history**: `temp-log.timer` (user unit, `scripts/scripts/temp-log.sh`) appends Tccd1, Tctl,
  load, GPU temp/util/watts, the focused window class and the outdoor temperature (Open-Meteo, same source
  as the smart-shell weather widget) every minute to
  `~/.local/state/temp-log/YYYY-MM.csv` (12 months kept). `fan-auto` writes its fan on/off events (each
  one means a 1-minute Tccd1 average over 72 °C (80 before the niche exhaust fan of 2026-12-31), or a hot GPU) to `fan-auto.log` in the same folder. The
  journal only keeps a day or two (CachyOS caps it at 50 MB), so read these before guessing past temperatures.
  `core-log.py` (same timer) writes per-core busy %, average and peak clock to `cores-YYYY-MM.csv` there:
  the data for per-core Curve Optimizer tuning.
- **Frame logs (every Steam game)**: `steam.desktop` starts Steam with `MANGOHUD=1` and `mangohud/.config/MangoHud/MangoHud.conf`
  hides the HUD and logs every frame to `~/.local/state/temp-log/fps/<game>_<date>.csv` (+ `_summary.csv` with avg,
  1% and 0.1% lows). `scripts/scripts/p99.py [csv]` gives frame time percentiles; `poe2-watch.py` follows PoE2 live.
  The old `~/benchmarks` folder is archived in `~/.local/state/temp-log/archive/benchmarks/`.
- **After a hard hang**: read `~/.local/state/temp-log/blackbox/` (newest file, last lines). `blackbox.service`
  (user, `scripts/scripts/blackbox.py`) writes Tccd1, Tctl, load, window and per-core busy %/clock every 2 s
  and fdatasyncs each line, so it holds the seconds before the hang (minute rows can lose ~90 s). 48 h kept.

### Package Management
- Use `paru` for everything (wraps pacman + AUR)
- `paru -S <pkg>` to install, `paru -Rns <pkg>` to remove with deps
- Before suggesting a package install, check if it's already installed: `paru -Q <pkg>`
- Before suggesting a tool, check if it works on Wayland/Hyprland

### Banned Packages (KDE stack)
**NEVER install these** — they pull in `kded6`, which hijacks the `org.kde.StatusNotifierWatcher` D-Bus name and silently kills the waybar systray:
- `dolphin` — use `thunar` instead
- `plasma-workspace`, `plasma-integration`, `xdg-desktop-portal-kde`, `kded`
- Any KDE/Plasma app that depends on `plasma-workspace`

These are also blocked in `/etc/pacman.conf` via `IgnorePkg`.

## Build & Test

_Add your build and test commands here_

## Conventions & Patterns

- Always verify tools work on **Wayland** before suggesting them
- Always check with `paru -Q` before suggesting installs
- Config files for Hyprland: `~/.config/hypr/`

## Language

- **All files in this repo must be written in English** — docs, comments, commit messages, scripts
- Conversation with the user can be in Portuguese (pt-BR), but nothing goes into the repo in Portuguese
