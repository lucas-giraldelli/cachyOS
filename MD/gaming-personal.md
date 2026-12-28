# Gaming on CachyOS — Personal Notes

Setup: AMD Ryzen 7 5800X3D · RTX 4080 16GB · 48GB RAM · CachyOS (Arch-based) · Hyprland/Wayland

---

## General Optimizations

### Launch Options Template

```
WINEESYNC=1 WINEFSYNC=1 DXVK_ASYNC=1 PROTON_NVIDIA_LIBS_NO_32BIT=1 __GL_SHADER_DISK_CACHE_SKIP_CLEANUP=1 MANGOHUD=1 MANGOHUD_CONFIG=position=top-right,fps=0,cpu_stats=0,gpu_stats=0 game-performance %command%
```

Append game-specific flags after `%command%` (e.g. `-dx11`).

> `MANGOHUD_CONFIG=position=top-right,fps=0,cpu_stats=0,gpu_stats=0` — shows only the frametime graph. Frametime is more useful than FPS: a stable 60fps with spiking frametimes means stutters; frametime exposes that instantly.

| Variable | Why |
|----------|-----|
| `WINEESYNC=1 WINEFSYNC=1` | Faster kernel sync primitives, reduces CPU overhead |
| `DXVK_ASYNC=1` | Compile shaders in background — no frame freeze on first encounter |
| `PROTON_NVIDIA_LIBS_NO_32BIT=1` | RTX 4000+ specific: disables 32-bit Nvidia libs that cause perf issues |
| `__GL_SHADER_DISK_CACHE_SKIP_CLEANUP=1` | Prevents Nvidia driver from evicting old shaders when cache fills |
| `game-performance` | CachyOS wrapper: switches power profile to performance for the game session, restores on exit |

### Don't combine `gamemoderun` with `ananicy-cpp`

`ananicy-cpp` runs as a system daemon and automatically manages process niceness for known apps. `gamemoderun` (Feral GameMode) also tries to set niceness on the game process — they conflict and can cause stutters.

**Solution**: use `game-performance` instead of `gamemoderun`. It doesn't touch niceness, so ananicy-cpp handles that without conflict.

### Shader Cache Size (Nvidia)

Default Nvidia shader cache limit is ~1GB. Large games exceed this and force recompilation every session.

Configured in `~/.config/environment.d/gaming.conf`:
```sh
__GL_SHADER_DISK_CACHE_SIZE=12000000000
```

Requires logout/login to apply.

### Steam Shader Pre-Caching

Disabled in `Steam → Settings → Downloads`:
- Allow background processing of Vulkan shaders → **off**
- Enable Shader Pre-Caching → **off**

**Why**: Steam's pre-cached shaders are compiled for Valve's Proton. They are not compatible with Proton-GE or proton-cachyos and don't get used anyway. DXVK builds its own cache on-the-fly via `DXVK_ASYNC=1`.

### DX12 Performance Drop on Nvidia (Linux)

Nvidia's Linux drivers do not implement GPU scheduling the same way as Windows. DX12 games via VKD3D-Proton show significant stutters and frame inconsistency — **this is a known Nvidia driver bug with no current workaround**.

> Reference: [Nvidia developer thread](https://forums.developer.nvidia.com/t/directx12-performance-is-terrible-on-linux/303207/488)

**Workaround**: use DX11 (`-dx11` launch flag) where the game supports it. DXVK (DX11 translation layer) is far more mature than VKD3D-Proton and produces stable frametimes on Nvidia.

### Proton Version Choice

- **Proton-GE**: good general choice, well-maintained, includes extra codecs and patches
- **proton-cachyos-slr**: recommended for games with EAC/BattlEye anti-cheat
- Avoid mixing `proton-cachyos` (non-SLR) with Steam Linux Runtime dependent games

### OptiScaler (Proton-CachyOS 11+)

Proton-CachyOS 11 natively integrates **OptiScaler**, which dynamically translates in-game upscalers (DLSS, XeSS, older FSR variants) into alternative backends — including FSR4. No manual DLL injection needed.

**Enable via Steam launch options:**
```
PROTON_OPTISCALER=1 %command%
```

Works the same in Heroic Games Launcher (paste into the Launch Options field in game properties).

**What it does**: intercepts native upscaler calls inside the game and reroutes them through whichever backend OptiScaler is configured for. Lets you use FSR4 even in games that only expose DLSS or XeSS natively.

---

## Hotkeys & Input Conflicts in Games

### fcitx5 — eats hotkeys and dead keys in games (locked down 2026-12-28)

fcitx5 is an input method framework, made for languages typed through a candidate
popup (Chinese, Japanese, Korean...). It was installed on 2026-04-20 for pt-BR accents,
which it is not needed for: the `us` + `intl` keymap in Hyprland already gives the dead
keys (`'` + `a` = `á`, `'` + `c` = `ç`).

While it ran, games under Proton/Wine (XWayland) sent their keys through it over XIM:

- `Ctrl+;` and `Super+;` opened its clipboard popup instead of reaching the game.
- `'`, `` ` ``, `~`, `^` and `"` were eaten as dead keys even with the `game` submap
  active, because fcitx5 applies its own `keyboard-us-intl` method and ignores the keymap
  switch in `game-submap.sh`. Its composition box showed up in the top-left corner.

The 2026-04-21 "removal" only dropped the Hyprland autostart and `environment.d` vars.
The packages (and their `/etc/xdg/autostart` entry) and the `XMODIFIERS=@im=fcitx`
export in `fish/config.fish` stayed, and fish starts Hyprland, so every app inherited it.

**Fix applied (2026-12-28)**: the fish exports and the WhatsApp launcher env removed, and
fcitx5 reinstalled alone with its `xim`, clipboard, quickphrase and other addons disabled, so
only Wayland clients reach it. It is still needed for Chromium, whose built-in compose table
turns `'` + `c` into `ć`. See `MD/history/2026-12-28-fcitx5-dead-keys-in-games.md`.
The keymap itself comes from Hyprland:
```lua
-- ~/.config/hypr/hyprland.lua
hl.config({
    input = {
        kb_layout  = "us",
        kb_variant = "intl",
    },
})
```

If a game eats a key again, check `XMODIFIERS` in `/proc/<game pid>/environ` and that
fcitx5 did not load `xim` first.

### `ALT` binds — game mode submap

Window management lives on `ALT` (split keyboard, right-hand ALT), so in a game `ALT+Q` would
**kill the game** (`killactive`), and `ALT+W/A/S/D`, `ALT+Z`, `ALT+V`... would fire too. `F7`
(fullscreen) also collides with game consoles.

**Fix**: `~/.config/hypr/scripts/game-submap.sh` (started on `hyprland.start`) listens on the Hyprland
event socket. While a `steam_app_*` window has focus it switches to the `game` submap, which only
keeps `ALT+[0-9]` (workspaces), media/volume keys, `Print`, `ALT+Print` and `SUPER+F10`. Every
other combo reaches the game. Switching workspace moves focus off the game, and the script drops
back to the normal binds.

- Check the current mode: `hyprctl submap` (`game` or `default`).
- Escape hatch if the script dies while a game is focused: `SUPER+Escape`.
- A game that is not `steam_app_*` (native Linux build, non-Steam launcher) needs its class added
  to the `case` in the script.

---

## Per-Game Notes

### Smite 2

**Proton version**: Proton-GE  
**API**: DX11 (`-dx11`)

**Launch options**:
```
WINEESYNC=1 WINEFSYNC=1 DXVK_ASYNC=1 PROTON_NVIDIA_LIBS_NO_32BIT=1 __GL_SHADER_DISK_CACHE_SKIP_CLEANUP=1 MANGOHUD=1 MANGOHUD_CONFIG=position=top-right,fps=0,cpu_stats=0,gpu_stats=0 game-performance %command% -dx11
```

**Why DX11**: Tested DX12 — severe micro-stutters throughout matches. Switching to DX11/DXVK resolved the frametime inconsistency almost entirely. This is the Nvidia/DX12 driver bug described above.

**Shader warmup**: first sessions in each new map area or with new ability effects will have brief single-frame hitches as DXVK compiles shaders. After first encounter they are cached permanently. Running a bot match before competitive play helps pre-warm common shaders.

**Other fixes applied**:
- Removed OpenRazer daemon (USB polling was generating interrupts during gameplay)
- Disabled UFW (firewall was blocking UDP game packets, generating kernel interrupts → stutters)
- Stopped TNS Docker stack during gaming (OpenSearch/Redis/MariaDB eating CPU/RAM)

---

### Slay the Spire 2

**Proton version**: Proton-GE  
**API**: Unity (OpenGL/Vulkan nativo — sem DXVK)

**Launch options**:
```
WINEESYNC=1 WINEFSYNC=1 PROTON_NVIDIA_LIBS_NO_32BIT=1 __GL_SHADER_DISK_CACHE_SKIP_CLEANUP=1 MANGOHUD=1 MANGOHUD_CONFIG=position=top-right,fps=0,cpu_stats=0,gpu_stats=0 game-performance %command%
```

> Sem `DXVK_ASYNC=1` — Unity não usa DX9/10/11, DXVK não se aplica.

## Troubleshooting Checklist

When a new game stutters:

1. Check DX version — try `-dx11` if DX12 is default (Nvidia/DX12 bug)
2. Check if `gamemoderun` is in launch options — replace with `game-performance`
3. Check running background services — `systemctl list-units --state=running` — stop heavy ones (Docker, etc.)
4. Check USB polling — if OpenRazer or similar HID daemons are running, stop them during gaming
5. Check UFW — if enabled, game UDP traffic may be getting blocked (`sudo ufw disable` to test)
6. Check if shader cache is warming up — first session per map/area is expected to have brief hitches
7. Check ProtonDB for game-specific flags and known issues
