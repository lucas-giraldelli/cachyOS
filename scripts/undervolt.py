#!/usr/bin/env python3
"""Curve Optimizer for the 5800X3D, live (until reboot), via the ryzen_smu driver.

Offsets are given as magnitudes and always applied as negative (an undervolt):
  undervolt.py                 show each core's offset and the temperatures
  undervolt.py 15              all 8 cores at -15
  undervolt.py 15 0=10 3=12    all at -15, core 0 at -10, core 3 at -12
  undervolt.py reset           back to 0 on every core

The boot value lives in /etc/systemd/system/ryzen-undervolt.service.
History: MD/history/2026-12-13-curve-optimizer-hangs.md (-30 and -20 hung the machine).
"""

import os
import struct
import sys
import time

SMU = "/sys/kernel/ryzen_smu_drv/"
CORES = 8
MAX_MAGNITUDE = 30


def read(path, size):
    with open(SMU + path, "rb") as f:
        return f.read(size)


def write(path, data):
    with open(SMU + path, "wb") as f:
        f.write(data)


def wait_idle():
    while struct.unpack("<I", read("mp1_smu_cmd", 4))[0] == 0:
        time.sleep(0.05)


def smu(op, arg):
    wait_idle()
    write("smu_args", struct.pack("<IIIIII", arg, 0, 0, 0, 0, 0))
    write("mp1_smu_cmd", struct.pack("<I", op))
    wait_idle()
    status = struct.unpack("<I", read("mp1_smu_cmd", 4))[0]
    if status != 1:
        sys.exit(f"SMU command {op:#x} failed with status {status:#x}")
    return struct.unpack("<IIIIII", read("smu_args", 24))[0]


def core_bits(core):
    return ((core & 8) << 5 | core & 7) << 20


def get_offset(core):
    value = smu(0x48, core_bits(core))
    return value - 2**32 if value > 2**31 else value


def set_offset(core, value):
    smu(0x35, core_bits(core) | value & 0xFFFF)


def temps():
    for hwmon in os.listdir("/sys/class/hwmon"):
        base = f"/sys/class/hwmon/{hwmon}/"
        if open(base + "name").read().strip() != "k10temp":
            continue
        found = {}
        for name in os.listdir(base):
            if name.endswith("_label"):
                label = open(base + name).read().strip()
                found[label] = int(open(base + name.replace("_label", "_input")).read()) / 1000
        return found
    return {}


def magnitude(text):
    value = abs(int(text))
    if value > MAX_MAGNITUDE:
        sys.exit(f"{text}: at most {MAX_MAGNITUDE}")
    return -value


def show():
    for core in range(CORES):
        print(f"core {core}: {get_offset(core)}")
    t = temps()
    if t:
        print(f"Tccd1 {t.get('Tccd1', '?')} °C (real die)   Tctl {t.get('Tctl', '?')} °C")


def main(args):
    if os.geteuid() != 0:
        os.execvp("sudo", ["sudo", sys.executable, os.path.abspath(__file__), *args])
    if not os.path.isfile(SMU + "version"):
        sys.exit("ryzen_smu driver not loaded")

    if not args:
        show()
        return
    if args == ["reset"]:
        smu(0x36, 0)
        show()
        return

    wanted = {}
    for arg in args:
        if "=" in arg:
            core, value = arg.split("=", 1)
            core = int(core.lstrip("cC"))
            if not 0 <= core < CORES:
                sys.exit(f"{arg}: cores are 0-{CORES - 1}")
            wanted[core] = magnitude(value)
        else:
            for core in range(CORES):
                wanted.setdefault(core, None)
            base = magnitude(arg)
            wanted = {c: (v if v is not None else base) for c, v in wanted.items()}
    for core, value in sorted(wanted.items()):
        set_offset(core, value)
    show()


if __name__ == "__main__":
    main(sys.argv[1:])
