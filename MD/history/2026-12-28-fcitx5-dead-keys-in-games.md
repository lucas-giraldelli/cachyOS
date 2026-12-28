# 2026-12-28: dead keys still eaten in games (fcitx5 via XIM)

## Symptom

Binding `'` or `´` in Far Far West (Proton, XWayland) did not work: the key was
swallowed and a small box appeared in the top-left corner of the screen.

## Cause

`scripts/game-submap.sh` drops the `intl` variant from Hyprland's keymap while a game
has focus, so the dead keys should not reach games. But `fish/config.fish` still
exported `XMODIFIERS=@im=fcitx` and `QT_IM_MODULE=fcitx`, and fish is the login shell
that starts Hyprland, so every app (Steam, Proton, the game) inherited them.
fcitx5 was also still installed and autostarted from `/etc/xdg/autostart`.

X11 apps then routed keys through fcitx5 over XIM. fcitx5 applies its own
`keyboard-us-intl` input method with dead keys, ignoring Hyprland's keymap, and the
box in the corner was its preedit (composition) window, which XWayland places at 0,0.

fcitx5 had been meant to go away earlier (`environment.d/fcitx5.conf` says so), but the
fish exports, the WhatsApp launcher env and the packages were left behind.

## Fix

- Removed the `QT_IM_MODULE` / `XMODIFIERS` exports from `fish/config.fish`.
- Removed `GTK_IM_MODULE=fcitx XMODIFIERS=@im=fcitx` from `whatsapp.desktop`.
- Uninstalled fcitx5 and added its packages to `IgnorePkg` in `/etc/pacman.conf`.
- Removed `--enable-wayland-ime` from `~/.config/chromium-flags.conf` (not in this repo). It
  hands dead-key composition to a Wayland input method; with none running, `'` + `c` gave
  nothing in Chromium. Without it Chromium composes through `~/.XCompose` (`'` + `c` = `ç`).

Dead keys outside games come from Hyprland's `us` + `intl` keymap alone; no input
method is needed. The old variables stay in the environment until the next login,
which is harmless once fcitx5 is gone (XIM finds no server and falls back to plain keys).
