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
- Uninstalled fcitx5 and blocked it in `IgnorePkg`.

## Why fcitx5 came back (same day), locked down

Without an input method, Chromium composes dead keys with its own built-in table, which
ignores `~/.XCompose` and the GTK cedilla module (both tested): `'` + `c` gives `ć`, not `ç`.
Only an input method fixes that, so fcitx5 was reinstalled alone (`fcitx5-gtk`, `-qt`,
`-configtool` and `-m17n` stay in `IgnorePkg`), reachable only by Wayland clients:

- `~/.config/fcitx5/config`: addons disabled with a numbered list (a plain
  `DisabledAddons=a,b` line is silently ignored, which is why the old clipboard fix never held):
  ```ini
  [Behavior/DisabledAddons]
  0=clipboard
  1=xim
  2=quickphrase
  3=ibusfrontend
  4=unicode
  5=fcitx4frontend
  6=notificationitem
  7=imselector
  8=kimpanel
  9=virtualkeyboard
  ```
  No `xim` means X11/XWayland apps (Proton games) never reach it. Trigger keys are empty and
  the input method info popup is off.
- `~/.config/fcitx5/profile`: one input method only, `keyboard-us-intl`.
- `~/.config/chromium-flags.conf`: `--enable-wayland-ime` kept, so Chromium hands
  composition to fcitx5 over text-input.
- No `XMODIFIERS` / `*_IM_MODULE` variables anywhere. It starts from the package's
  `/etc/xdg/autostart` entry.

These files are not in this repo (fcitx5 rewrites its config, which would replace a stow
symlink). Loaded addons should be `wayland xcb waylandim keyboard dbus dbusfrontend
classicui notifications`; check with `fcitx5 -d` output or `fcitx5-remote`.

Confirmed working on 2026-12-28 after a reboot: `'` + `c` gives `ç` in Chromium (WhatsApp), and `'` binds
fine in Far Far West (no composition box).
