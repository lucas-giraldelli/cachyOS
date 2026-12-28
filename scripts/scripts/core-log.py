#!/usr/bin/env python3
"""Append per-core load and clock to a monthly CSV, run every minute by temp-log.service.

For each physical core (0-7, both SMT threads merged):
  cN_busy  % busy over the whole minute since the last run (/proc/stat delta, mean of the 2 threads)
  cN_mhz   average clock over a 5 s sample (max of the 2 threads)
  cN_peak  highest clock seen in that sample
plus the focused window class, to tell games from everything else.

Feeds the per-core Curve Optimizer tuning (scripts/undervolt.py): a core that spends its time at
peak clock on light load is the one that fails first with a deep offset.
Files: ~/.local/state/temp-log/cores-YYYY-MM.csv, beside temp-log's CSVs.
"""
import glob
import json
import os
import subprocess
import time
from pathlib import Path

DIR = Path.home() / ".local/state/temp-log"
STATE = DIR / "core-log.state"  # last /proc/stat, for the per-minute busy %
CPU = "/sys/devices/system/cpu"


def threads():
    """thread number -> physical core id"""
    out = {}
    for path in glob.glob(f"{CPU}/cpu[0-9]*/topology/core_id"):
        out[int(path.split("/")[-3][3:])] = int(open(path).read())
    return out


def proc_stat():
    """thread -> (busy, total) jiffies"""
    out = {}
    for line in open("/proc/stat"):
        if line.startswith("cpu") and line[3].isdigit():
            name, *v = line.split()
            v = list(map(int, v))
            idle = v[3] + v[4]
            out[int(name[3:])] = (sum(v) - idle, sum(v))
    return out


def window():
    try:
        out = subprocess.run(["hyprctl", "activewindow", "-j"], capture_output=True, text=True, timeout=2).stdout
        return json.loads(out).get("class", "").replace(",", "")
    except (OSError, ValueError, subprocess.SubprocessError):
        return ""


def main():
    core_of = threads()
    cores = sorted(set(core_of.values()))

    now = proc_stat()
    busy = {}
    try:
        before = {int(k): tuple(v) for k, v in json.loads(STATE.read_text()).items()}
        for t, (b, tot) in now.items():
            if t in before and tot > before[t][1]:
                busy[t] = 100 * (b - before[t][0]) / (tot - before[t][1])
    except (OSError, ValueError):
        pass
    DIR.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(now))

    samples = {t: [] for t in core_of}
    for _ in range(10):
        for t in core_of:
            try:
                samples[t].append(int(open(f"{CPU}/cpu{t}/cpufreq/scaling_cur_freq").read()) // 1000)
            except OSError:
                pass
        time.sleep(0.5)

    row = [time.strftime("%Y-%m-%dT%H:%M:%S"), window()]
    for c in cores:
        ts = [t for t in core_of if core_of[t] == c]
        b = [busy[t] for t in ts if t in busy]
        row.append(f"{sum(b) / len(b):.0f}" if b else "")
        avgs = [sum(samples[t]) / len(samples[t]) for t in ts if samples[t]]
        row.append(f"{max(avgs):.0f}" if avgs else "")
        peaks = [max(samples[t]) for t in ts if samples[t]]
        row.append(str(max(peaks)) if peaks else "")

    path = DIR / time.strftime("cores-%Y-%m.csv")
    if not path.exists() or path.stat().st_size == 0:
        head = ["time", "window"] + [f"c{c}_{k}" for c in cores for k in ("busy", "mhz", "peak")]
        path.write_text(",".join(head) + "\n")
    with path.open("a") as f:
        f.write(",".join(row) + "\n")
    for old in DIR.glob("cores-*.csv"):
        if time.time() - old.stat().st_mtime > 370 * 86400:
            old.unlink()


if __name__ == "__main__":
    main()
