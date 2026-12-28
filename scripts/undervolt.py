#!/usr/bin/env python3
"""Curve Optimizer for the 5800X3D, live (until reboot), via the ryzen_smu driver.

Offsets are given as magnitudes and always applied as negative (an undervolt):
  undervolt.py  (or -l)        show each core's offset and the temperatures
  undervolt.py 15              all 8 cores at -15
  undervolt.py 15 0=10 3=12    all at -15, core 0 at -10, core 3 at -12
  undervolt.py reset           back to 0 on every core
  add --save                   also make it the boot value: installs this script to
                               /usr/local/lib/ryzen-undervolt/ and rewrites
                               ryzen-undervolt.service (in the repo and in /etc)
  add --boot                   only the boot value, nothing changes until the reboot
History: MD/history/2026-12-13-curve-optimizer-hangs.md (-30 and -20 hung the machine).
"""

import collections
import os
import shutil
import struct
import subprocess
import sys
import time

SMU = "/sys/kernel/ryzen_smu_drv/"
CORES = 8
MAX_MAGNITUDE = 30
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_UNIT = os.path.join(REPO, "system/etc/systemd/system/ryzen-undervolt.service")
ETC_UNIT = "/etc/systemd/system/ryzen-undervolt.service"
INSTALLED = "/usr/local/lib/ryzen-undervolt/undervolt.py"

UNIT = """[Unit]
Description=5800X3D undervolt: Curve Optimizer {summary}
# Written by `undervolt --save` (scripts/undervolt.py), runtime only: a boot without
# this service brings the stock curve back. Unstable (hangs, games closing)?
# systemctl disable ryzen-undervolt, reboot, then back off the failing core.
# History: MD/history/2026-12-13-curve-optimizer-hangs.md
After=systemd-modules-load.service
ConditionPathExists=/sys/kernel/ryzen_smu_drv/version

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 {installed} {args}
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
"""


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


def boot_offsets():
    """What ryzen-undervolt.service applies at the next boot, per core (None if unknown)."""
    try:
        line = next(l for l in open(ETC_UNIT) if l.startswith("ExecStart="))
    except (OSError, StopIteration):
        return [None] * CORES
    words = line.split()
    if "-o" in words:  # the old ruv.py service: -c N -o VALUE
        count = int(words[words.index("-c") + 1]) if "-c" in words else 1
        value = int(words[words.index("-o") + 1])
        return [value if core < count else None for core in range(CORES)]
    args = [w for w in words[words.index(INSTALLED) + 1:] if not w.startswith("-")] \
        if INSTALLED in words else []
    return list(parse(args).values()) if args else [None] * CORES


def show():
    boot = boot_offsets()
    print("core   now   boot")
    for core in range(CORES):
        b = "?" if boot[core] is None else boot[core]
        mark = "" if boot[core] == get_offset(core) else "  <- changes on reboot"
        print(f"  {core}   {get_offset(core):>4}   {b:>4}{mark}")
    t = temps()
    if t:
        print(f"Tccd1 {t.get('Tccd1', '?')} °C (real die)   Tctl {t.get('Tctl', '?')} °C")


def save(offsets):
    if os.path.abspath(__file__) == INSTALLED:
        sys.exit("--save/--boot: run the repo copy (scripts/undervolt.py), not the installed one")
    base = collections.Counter(offsets).most_common(1)[0][0]
    others = [f"{core}={-value}" for core, value in enumerate(offsets) if value != base]
    args = " ".join([str(-base), *others])
    summary = f"{base} on all cores" + "".join(
        f", core {core} at {value}" for core, value in enumerate(offsets) if value != base)
    unit = UNIT.format(summary=summary, installed=INSTALLED, args=args)

    os.makedirs(os.path.dirname(INSTALLED), exist_ok=True)
    shutil.copyfile(os.path.abspath(__file__), INSTALLED)
    os.chmod(INSTALLED, 0o755)
    with open(ETC_UNIT, "w") as f:
        f.write(unit)
    owner = os.stat(REPO)
    with open(REPO_UNIT, "w") as f:
        f.write(unit)
    os.chown(REPO_UNIT, owner.st_uid, owner.st_gid)
    subprocess.run(["systemctl", "daemon-reload"], check=True)
    print(f"saved as the boot value: undervolt {args}\n")


def main(args):
    if os.geteuid() != 0:
        os.execvp("sudo", ["sudo", sys.executable, os.path.abspath(__file__), *args])
    if not os.path.isfile(SMU + "version"):
        sys.exit("ryzen_smu driver not loaded")

    boot_only = "--boot" in args
    keep = boot_only or "--save" in args
    args = [a for a in args if a not in ("--save", "--boot", "-l", "--list")]

    if not args:
        offsets = [get_offset(core) for core in range(CORES)]
    elif args == ["reset"]:
        offsets = [0] * CORES
    else:
        current = [get_offset(core) for core in range(CORES)]
        offsets = [current[c] if v is None else v for c, v in parse(args).items()]

    if args and not boot_only:
        if args == ["reset"]:
            smu(0x36, 0)
        else:
            for core, value in enumerate(offsets):
                set_offset(core, value)
    if keep:
        save(offsets)
    show()


def parse(args):
    wanted = {core: None for core in range(CORES)}
    for arg in args:
        if "=" in arg:
            core, value = arg.split("=", 1)
            core = int(core.lstrip("cC"))
            if not 0 <= core < CORES:
                sys.exit(f"{arg}: cores are 0-{CORES - 1}")
            wanted[core] = magnitude(value)
        else:
            base = magnitude(arg)
            wanted = {c: (base if v is None else v) for c, v in wanted.items()}
    return wanted


if __name__ == "__main__":
    main(sys.argv[1:])
