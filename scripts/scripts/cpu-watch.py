#!/usr/bin/env python3
"""Finds a process stuck burning a whole CPU core, restarts it when it is a
background service, and says so in a notification that stays until closed.

On 2026-12-23 xdg-desktop-portal-hyprland had been spinning at 96% of a core
for 3 days: it only heated the PC, and nothing said so.

Runs every minute from cpu-watch.timer. Each run compares the CPU time every
process used since the last one:
- a systemd user service over BUSY % of a core for a whole day (STUCK_MIN
  minutes) is restarted. Stuck again within AGAIN_H hours, it is left alone
  and only reported.
- the session itself (Hyprland and what it runs, D-Bus) is never restarted,
  only reported, as is any other program. Games are left out.
A quiet minute takes CALM minutes off the count, so one dip doesn't start it
over but real work with pauses never adds up.

CPU_WATCH_* variables override the limits (for tests)."""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

BUSY = float(os.environ.get("CPU_WATCH_BUSY", 85))              # % of one core
STUCK_MIN = float(os.environ.get("CPU_WATCH_STUCK_MIN", 24 * 60))
CALM = 10
AGAIN_H = 72
# Restarting one of these takes the session down with it.
NEVER = re.compile(r"^(wayland-|dbus|user@|init\.scope)")
GAMES = re.compile(r"steam|gamescope|proton|wine|lutris|heroic", re.I)
STATE = Path(os.environ.get("CPU_WATCH_STATE") or Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")) / "cpu-watch.json")
TICK = os.sysconf("SC_CLK_TCK")


def processes():
    """{"pid:start": (cpu seconds, name, systemd unit)} of this user's processes."""
    out = {}
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():
            continue
        try:
            if p.stat().st_uid != os.getuid():
                continue
            stat = (p / "stat").read_text()
            fields = stat[stat.rindex(")") + 2:].split()
            cmd = (p / "cmdline").read_bytes().split(b"\0")[0].decode(errors="replace")
            name = os.path.basename(cmd) or stat[stat.index("(") + 1:stat.rindex(")")]
            unit = (p / "cgroup").read_text().strip().rsplit("/", 1)[-1]
        except (OSError, ValueError, IndexError):
            continue  # gone meanwhile
        out[f"{p.name}:{fields[19]}"] = ((int(fields[11]) + int(fields[12])) / TICK, name, unit)
    return out


def notify(title, body, replaces=None):
    """A critical one stays on screen until it's closed. Returns its id."""
    cmd = ["notify-send", "-u", "critical", "-a", "CPU", "-p", title, body]
    if replaces:
        cmd[1:1] = ["-r", replaces]
    return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()


def lasted(seconds):
    hours = seconds / 3600
    return f"{seconds / 60:.0f} min" if hours < 2 else f"{hours:.0f} h" if hours < 48 else f"{hours / 24:.0f} days"


def restart(unit, name, seconds):
    title = f"{name} was stuck"
    why = f"It used a whole CPU core for {lasted(seconds)}, doing nothing useful."
    note = notify(title, f"{why} Restarting it...")
    try:
        ok = subprocess.run(["systemctl", "--user", "restart", unit], timeout=60).returncode == 0
    except subprocess.TimeoutExpired:
        ok = False
    done = "Restarted, back to normal." if ok else f"The restart failed. Try: systemctl --user restart {unit}"
    notify(title, f"{why} {done}", note)
    print(f"{unit}: stuck {lasted(seconds)}, restart {'ok' if ok else 'FAILED'}")


def main():
    now = time.monotonic()
    try:
        old = json.loads(STATE.read_text())
    except (OSError, ValueError):
        old = {}
    # A long gap (suspend, the timer off) says nothing about the minutes between.
    gap = now - old.get("at", now)
    fresh = 0 < gap < 300
    seen, restarted = {}, old.get("restarted", {})
    for key, (cpu, name, unit) in processes().items():
        was = old.get("seen", {}).get(key, {})
        busy, told = was.get("busy", 0.0), was.get("told", False)
        if fresh and "cpu" in was:
            busy = busy + gap if (cpu - was["cpu"]) / gap * 100 >= BUSY else max(busy - CALM * gap, 0.0)
            told = told and busy > 0
        service = unit.endswith(".service") and not NEVER.match(unit)
        if busy >= STUCK_MIN * 60 and not told and not GAMES.search(unit + " " + name):
            told = True
            if service and time.time() - restarted.get(unit, 0) > AGAIN_H * 3600:
                restarted[unit] = time.time()
                restart(unit, name, busy)
            elif service:
                notify(f"{name} is stuck again", f"It was restarted less than {AGAIN_H // 24} days ago and is using a whole CPU core again ({lasted(busy)}). Not restarting it twice: look into {unit}.")
            else:
                notify(f"{name} is using a whole CPU core", f"For {lasted(busy)} now. If it isn't working on something, it may be stuck: close it (process {key.split(':')[0]}).")
        seen[key] = {"cpu": cpu, "busy": busy, "told": told}
    STATE.write_text(json.dumps({"at": now, "seen": seen, "restarted": restarted}))


if __name__ == "__main__":
    sys.exit(main())
