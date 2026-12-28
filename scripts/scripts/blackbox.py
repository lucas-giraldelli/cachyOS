#!/usr/bin/env python3
"""Flight recorder for hangs: one line every 2 s, forced to disk at once (fdatasync).

temp-log's minute rows are not enough after a hard hang (a Curve Optimizer offset too deep): a whole
minute can pass between rows, and writes sit in the page cache for ~30 s (btrfs commit) before they
reach the SSD, so the last minute and a half is lost. Here every line is on disk ~2 s after it is taken.

Columns: time, Tccd1, Tctl, 1-min load, focused window (refreshed every 10 s), then per physical core
busy % over the last 2 s and current clock in MHz: c0_busy, c0_mhz, ... c7_busy, c7_mhz.
Files: ~/.local/state/temp-log/blackbox/YYYY-MM-DDTHH.csv (one per hour), kept 48 hours.
After a hang: the newest file's last lines are the seconds before it.
"""
import glob
import json
import os
import subprocess
import time
from pathlib import Path

DIR = Path.home() / ".local/state/temp-log/blackbox"
STEP = 2
KEEP_HOURS = 48
CPU = "/sys/devices/system/cpu"


def k10temp():
    for h in glob.glob("/sys/class/hwmon/hwmon*"):
        if open(f"{h}/name").read().strip() == "k10temp":
            labels = {}
            for label in glob.glob(f"{h}/temp*_label"):
                labels[open(label).read().strip()] = label.replace("_label", "_input")
            return labels
    return {}


def read_temp(path):
    try:
        return f"{int(open(path).read()) / 1000:.1f}"
    except (OSError, TypeError, ValueError):
        return ""


def proc_stat():
    out = {}
    for line in open("/proc/stat"):
        if line.startswith("cpu") and line[3].isdigit():
            name, *v = line.split()
            v = list(map(int, v))
            out[int(name[3:])] = (sum(v) - v[3] - v[4], sum(v))
    return out


def window():
    try:
        out = subprocess.run(["hyprctl", "activewindow", "-j"], capture_output=True, text=True, timeout=2).stdout
        return json.loads(out).get("class", "").replace(",", "")
    except (OSError, ValueError, subprocess.SubprocessError):
        return ""


def main():
    DIR.mkdir(parents=True, exist_ok=True)
    sensors = k10temp()
    core_of = {}
    for path in glob.glob(f"{CPU}/cpu[0-9]*/topology/core_id"):
        core_of[int(path.split("/")[-3][3:])] = int(open(path).read())
    cores = sorted(set(core_of.values()))
    head = ",".join(["time", "tccd1", "tctl", "load1", "window"]
                    + [f"c{c}_{k}" for c in cores for k in ("busy", "mhz")])

    before = proc_stat()
    win, win_at = "", 0.0
    f, f_hour = None, None
    while True:
        time.sleep(STEP)
        now = proc_stat()
        if time.monotonic() - win_at >= 10:
            win, win_at = window(), time.monotonic()

        row = [time.strftime("%Y-%m-%dT%H:%M:%S"), read_temp(sensors.get("Tccd1")),
               read_temp(sensors.get("Tctl")), open("/proc/loadavg").read().split()[0], win]
        for c in cores:
            ts = [t for t in core_of if core_of[t] == c]
            busy = [100 * (now[t][0] - before[t][0]) / (now[t][1] - before[t][1])
                    for t in ts if t in before and now[t][1] > before[t][1]]
            mhz = []
            for t in ts:
                try:
                    mhz.append(int(open(f"{CPU}/cpu{t}/cpufreq/scaling_cur_freq").read()) // 1000)
                except OSError:
                    pass
            row += [f"{sum(busy) / len(busy):.0f}" if busy else "", str(max(mhz)) if mhz else ""]
        before = now

        hour = time.strftime("%Y-%m-%dT%H")
        if hour != f_hour:
            if f:
                f.close()
            path = DIR / f"{hour}.csv"
            new = not path.exists() or path.stat().st_size == 0
            f, f_hour = open(path, "a"), hour
            if new:
                f.write(head + "\n")
            for old in DIR.glob("*.csv"):
                if time.time() - old.stat().st_mtime > KEEP_HOURS * 3600:
                    old.unlink()
        f.write(",".join(row) + "\n")
        f.flush()
        os.fdatasync(f.fileno())


if __name__ == "__main__":
    main()
