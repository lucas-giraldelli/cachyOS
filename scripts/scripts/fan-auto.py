#!/home/lukesh/.local/share/tinytuya-venv/bin/python
"""Switch the desk fan (Tuya plug OFFICE2FAN) from the PC's state.

The fan goes on when any of these holds, and off once none has held for a while:
  - CPU hot: the 1-minute average of Tccd1 (the real die, not Tctl) is high.
    Tccd1 jumps 10+ C between 5 s samples on this 5800X3D, so single readings are useless.
  - GPU hot.
  - ComfyUI is running (MOSS, Hi3D and the rest of the asset pipeline run inside it),
    however it was started.

The loop owns the plug: every SYNC seconds it reads the plug and puts it back to the
wanted state, so a fan left on (by hand, or by a restart) goes off when all is calm
(user's choice 2026-12-11: only this script switches the fan).

    fan-auto.py            # the loop (fan-auto.service)
    fan-auto.py on|off     # switch by hand (the loop undoes it within SYNC seconds)
    fan-auto.py status     # plug state and what the loop would want now

Plug id and local key come from ~/.config/tuya/devices.json (tinytuya Cloud export,
kept out of the repo). The plug runs Tuya protocol 3.5.
"""
import json
import os
import statistics
import sys
import time
from collections import deque
from pathlib import Path

import tinytuya

NAME = "OFFICE2FAN"
IP_HINT = "192.168.100.103"  # DHCP; rediscovered by id when it stops answering
DEVICES = Path.home() / ".config/tuya/devices.json"
COMFY_DIR = Path.home() / "ComfyUI"

CPU_ON, CPU_OFF = 72.0, 68.0  # Tccd1, 1-minute average (72 since the niche exhaust fan, 2026-12-31)
GPU_ON, GPU_OFF = 70, 60
OFF_AFTER = 180  # seconds everything must stay calm before the fan goes off
STEP = 5
WINDOW = 12  # samples in the CPU average (STEP * WINDOW = 60 s)
SYNC = 30  # seconds between checks of the plug's real state


EVENTS = Path.home() / ".local/state/temp-log/fan-auto.log"  # beside temp-log's CSVs


def log(msg):
    """To the journal, and to EVENTS: the journal here only keeps a day or two (50 MB cap)."""
    print(msg, flush=True)
    try:
        EVENTS.parent.mkdir(parents=True, exist_ok=True)
        with EVENTS.open("a") as f:
            f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}\n")
    except OSError:
        pass


class Plug:
    def __init__(self):
        dev = next(d for d in json.loads(DEVICES.read_text()) if d["name"] == NAME)
        self.id, self.key, self.ip = dev["id"], dev["key"], IP_HINT
        self.dev = None

    def _connect(self):
        self.dev = tinytuya.OutletDevice(self.id, self.ip, self.key, version=3.5)
        self.dev.set_socketTimeout(3)
        self.dev.set_socketRetryLimit(1)

    def _call(self, fn):
        for attempt in range(2):
            if self.dev is None:
                self._connect()
            r = fn(self.dev)
            if isinstance(r, dict) and "Error" not in r:
                return r
            # No answer: the IP may have changed. Look the plug up by id once.
            self.dev = None
            if attempt == 0:
                found = tinytuya.find_device(dev_id=self.id)
                if found and found.get("ip") and found["ip"] != self.ip:
                    log(f"plug moved {self.ip} -> {found['ip']}")
                    self.ip = found["ip"]
        raise OSError(f"plug not answering: {r}")

    def is_on(self):
        return bool(self._call(lambda d: d.status())["dps"]["1"])

    def set(self, on):
        self._call(lambda d: d.turn_on() if on else d.turn_off())


def cpu_temp():
    for h in Path("/sys/class/hwmon").iterdir():
        if (h / "name").read_text().strip() == "k10temp":
            return int((h / "temp3_input").read_text()) / 1000  # Tccd1
    raise OSError("k10temp not found")


def gpu_temp():
    out = os.popen("nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits").read()
    return int(out.split()[0])


def comfy_running():
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():
            continue
        try:
            cmd = (p / "cmdline").read_bytes().split(b"\0")
            if b"main.py" in cmd and Path(os.readlink(p / "cwd")) == COMFY_DIR:
                return True
        except OSError:
            continue
    return False


def reasons(cpu_avg, gpu, comfy, fan_wanted):
    """Why the fan should run; hysteresis keeps it on until temps drop below the OFF marks."""
    cpu_lim = CPU_OFF if fan_wanted else CPU_ON
    gpu_lim = GPU_OFF if fan_wanted else GPU_ON
    why = []
    if cpu_avg >= cpu_lim:
        why.append(f"CPU {cpu_avg:.0f}C")
    if gpu >= gpu_lim:
        why.append(f"GPU {gpu}C")
    if comfy:
        why.append("ComfyUI")
    return why


def loop():
    plug = Plug()
    cpu = deque(maxlen=WINDOW)
    wanted = False
    calm_since = None
    next_sync = 0.0
    while True:
        try:
            cpu.append(cpu_temp())
            # Until a full minute is in, the CPU counts as calm: one 83 C spike at
            # start-up switched the fan on (2026-12-11).
            full = len(cpu) == WINDOW
            cpu_avg = statistics.mean(cpu) if full else 0.0
            why = reasons(cpu_avg, gpu_temp(), comfy_running(), wanted)
        except Exception as e:  # sensors glitch: skip the sample
            log(f"sample failed: {e}")
            time.sleep(STEP)
            continue

        now = time.monotonic()
        if why:
            calm_since = None
            if not wanted:
                wanted, next_sync = True, 0.0
                log("fan on: " + ", ".join(why))
        else:
            calm_since = calm_since or now
            if wanted and now - calm_since >= OFF_AFTER:
                wanted, next_sync = False, 0.0
                log("fan off: calm for 3 min")

        # Enforce the wanted state; while calm, wait for a full minute of CPU
        # samples first so a hot start-up does not switch the fan off and on.
        if now >= next_sync and (wanted or full):
            try:
                if plug.is_on() != wanted:
                    plug.set(wanted)
                    log(f"plug put back {'on' if wanted else 'off'}")
                next_sync = now + SYNC
            except Exception as e:
                log(f"plug check failed, retrying: {e}")
                next_sync = now + STEP
        time.sleep(STEP)


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else "loop"
    if arg == "loop":
        loop()
    plug = Plug()
    if arg in ("on", "off"):
        plug.set(arg == "on")
    elif arg == "status":
        c, g, comfy = cpu_temp(), gpu_temp(), comfy_running()
        print(f"plug {'on' if plug.is_on() else 'off'} | Tccd1 {c:.0f}C (now) GPU {g}C ComfyUI {comfy}")
        print("on from this instant reading (the loop uses the 1-min CPU average):", ", ".join(reasons(c, g, comfy, False)) or "no")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
