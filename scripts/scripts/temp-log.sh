#!/usr/bin/env bash
# Append one line of temperatures to a monthly CSV, run every minute by temp-log.timer.
# Columns: time, Tccd1 (real die), Tctl, 1-min load, GPU temp/util/power, focused window class.
# Judge CPU temperatures as a delta over the room temperature (see CLAUDE.md).
# Files: ~/.local/state/temp-log/YYYY-MM.csv, kept for 12 months.
set -u
dir="$HOME/.local/state/temp-log"
mkdir -p "$dir"
file="$dir/$(date +%Y-%m).csv"
[ -s "$file" ] || echo "time,tccd1,tctl,load1,gpu_temp,gpu_util,gpu_watts,window" > "$file"

tccd1="" tctl=""
for h in /sys/class/hwmon/hwmon*; do
    [ "$(cat "$h/name")" = k10temp ] || continue
    for label in "$h"/temp*_label; do
        value=$(( $(cat "${label%_label}_input") / 100 ))
        value="$((value / 10)).$((value % 10))"
        case "$(cat "$label")" in
            Tccd1) tccd1=$value ;;
            Tctl) tctl=$value ;;
        esac
    done
done
load=$(cut -d' ' -f1 /proc/loadavg)
gpu=$(timeout 5 nvidia-smi --query-gpu=temperature.gpu,utilization.gpu,power.draw \
    --format=csv,noheader,nounits 2>/dev/null | tr -d ' ')
[ -n "$gpu" ] || gpu=",,"
window=""
if [ -n "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]; then
    window=$(timeout 2 hyprctl activewindow -j 2>/dev/null \
        | sed -n 's/^ *"class": "\(.*\)",$/\1/p' | head -n1 | tr -d ',')
fi
echo "$(date +%FT%T),$tccd1,$tctl,$load,$gpu,$window" >> "$file"

find "$dir" -name '*.csv' -mtime +370 -delete
