#!/usr/bin/env bash
# Switch to the "game" submap while a Steam game window has focus, so ALT
# binds (killactive, movefocus, ...) reach the game instead of Hyprland.
# The "game" submap keeps ALT+[0-9], so switching workspaces still works;
# leaving the game window drops back to the normal binds.
# The live wallpaper (mpvpaper) is paused while a game has focus: it is hidden
# anyway and takes most of a core the game needs.
# ALT + mouse drag/resize is unbound while a game has focus: mouse binds stay
# active in a submap, and games use ALT+click.
# Notification popups wait while a game has focus (smart-shell holds them and
# shows them on leaving): a card over the game takes its mouse clicks.
# The keyboard drops the "intl" variant while a game has focus: its dead keys
# (' ` ~ ^ ") wait for a second key, so games never see them as hotkeys.

NOTIF=(qs ipc -p "$HOME/projects/smart-shell/shell" call notifications setGaming)
SOCK="$XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket2.sock"
current=""

socat -U - UNIX-CONNECT:"$SOCK" | while IFS= read -r line; do
    case "$line" in
        submap\>\>*)
            current="${line#submap>>}"
            ;;
        activewindow\>\>*|configreloaded\>\>*)
            if [[ "$line" == configreloaded* ]]; then
                # a reload restores the ALT+mouse binds and resets the submap
                # while the game may still have focus: apply the game state again
                class="$(hyprctl activewindow -j 2>/dev/null | sed -n 's/^ *"class": "\(.*\)",$/\1/p' | head -n1)"
            else
                class="${line#activewindow>>}"
                class="${class%%,*}"
            fi
            # no window: the keyboard went to a layer surface (the price-check
            # panel over the game takes it while open). Keep the game state.
            [ -z "$class" ] && continue
            # Ask Hyprland for the real submap: a config reload resets it
            # without telling us. Only touch it when entering or leaving a
            # game, so a manually entered submap (e.g. resize) is left alone.
            current="$(hyprctl submap 2>/dev/null)"
            [ "$current" = default ] && current=""
            # A price-check overlay window (Exiled Exchange 2) over the game counts
            # as the game, or ALT+click drags windows.
            if [[ "$class" == steam_app_* || "$class" == exiled-exchange-2 ]]; then
                [ "$current" != game ] && hyprctl dispatch 'hl.dsp.submap("game")' > /dev/null
                hyprctl eval 'hl.unbind("ALT + mouse:272"); hl.unbind("ALT + mouse:273")' > /dev/null
                hyprctl eval 'SetKbVariant("")' > /dev/null
                pkill -STOP -x mpvpaper
                "${NOTIF[@]}" true >/dev/null 2>&1
            else
                if [ "$current" = game ]; then
                    hyprctl dispatch 'hl.dsp.submap("reset")' > /dev/null
                    hyprctl eval 'hl.bind("ALT + mouse:272", hl.dsp.window.drag(), { mouse = true }); hl.bind("ALT + mouse:273", hl.dsp.window.resize(), { mouse = true })' > /dev/null
                fi
                hyprctl eval 'SetKbVariant("intl")' > /dev/null
                pkill -CONT -x mpvpaper
                "${NOTIF[@]}" false >/dev/null 2>&1
            fi
            ;;
    esac
done
