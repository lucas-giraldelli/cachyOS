#!/usr/bin/env python3
"""Copy the saved PoE2 keybinds (keys.ini) into the game's config.

Only keys present in both files are overwritten; every other setting, and any
keybind the game added after keys.ini was saved, is kept. Run with the game
closed: PoE2 rewrites its config on exit.
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CONFIG = Path.home() / (
    ".local/share/Steam/steamapps/compatdata/2694490/pfx/drive_c/users/"
    "steamuser/Documents/My Games/Path of Exile 2/poe2_production_Config.ini"
)
SECTIONS = {"ACTION_KEYS", "WASD_ACTION_KEYS"}


def read_saved(path):
    saved, section = {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(";") or not line.strip():
            continue
        if line.startswith("["):
            section = line.strip("[]")
        elif section in SECTIONS and "=" in line:
            key, value = line.split("=", 1)
            saved[(section, key)] = value
    return saved


def main():
    config = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CONFIG
    running = subprocess.run(["pgrep", "-f", r"PathOfExile(Steam)?\.exe"], capture_output=True)
    if running.returncode == 0:
        sys.exit("Path of Exile 2 is running; close it first.")

    saved = read_saved(HERE / "keys.ini")
    raw = config.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    newline = "\r\n" if b"\r\n" in raw else "\n"

    out, section, changed = [], None, 0
    for line in raw.decode("utf-8-sig").splitlines():
        if line.startswith("["):
            section = line.strip("[]")
        elif section in SECTIONS and "=" in line:
            key, value = line.split("=", 1)
            wanted = saved.get((section, key))
            if wanted is not None and wanted != value:
                line = f"{key}={wanted}"
                changed += 1
        out.append(line)

    backup = config.with_suffix(".ini.bak")
    shutil.copy2(config, backup)
    data = (newline.join(out) + newline).encode("utf-8")
    config.write_bytes((b"\xef\xbb\xbf" if bom else b"") + data)
    print(f"{changed} keybinds restored; previous config saved as {backup.name}")


if __name__ == "__main__":
    main()
