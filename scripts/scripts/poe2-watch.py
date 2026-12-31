#!/usr/bin/env python3
"""Follow the newest MangoHud log of PoE2 and print frame time spikes as they happen."""
import glob, os, time, statistics, collections, datetime as dt
DIR = os.path.expanduser("~/.local/state/temp-log/fps")
def newest():
    c = [p for p in glob.glob(f"{DIR}/PathOfExile*.csv") if not p.endswith("_summary.csv")]
    return max(c, key=os.path.getmtime) if c else None
start = time.time()
while True:
    p = newest()
    if p and os.path.getmtime(p) > start - 5: break
    time.sleep(5)
print(f"seguindo {os.path.basename(p)}", flush=True)
t0 = os.path.getctime(p)
f = open(p); cols = None; win = collections.deque(maxlen=600); buf = ""
ev = None; idle = 0; last_rep = time.time(); allft = []
while True:
    chunk = f.read()
    if not chunk:
        idle += 1
        if idle > 60 and not any("PathOfExile" in open(f"/proc/{d}/cmdline", errors="ignore").read()
                                 for d in os.listdir("/proc") if d.isdigit() and os.path.exists(f"/proc/{d}/cmdline")):
            break
        time.sleep(1); continue
    idle = 0; buf += chunk
    *lines, buf = buf.split("\n")
    for ln in lines:
        r = ln.split(",")
        if r[0] == "fps": cols = {k: i for i, k in enumerate(r)}; continue
        if not cols or len(r) != len(cols): continue
        try: ft = float(r[cols["frametime"]]); el = int(r[cols["elapsed"]]) / 1e9
        except ValueError: continue
        allft.append(ft)
        med = statistics.median(win) if len(win) > 100 else None
        win.append(ft)
        if ev and el - ev["end"] > 0.5:
            print(ev["msg"] + f" pior {ev['worst']:.1f} ms, {ev['n']} quadro(s)", flush=True); ev = None
        if med and ft > max(2.5 * med, med + 8):
            if ev and el - ev["end"] < 0.5:
                ev["end"] = el; ev["worst"] = max(ev["worst"], ft); ev["n"] += 1
            else:
                if ev:
                    print(ev["msg"] + f" pior {ev['worst']:.1f} ms, {ev['n']} quadro(s)", flush=True)
                g = lambda k: r[cols[k]] if k in cols else "?"
                ev = {"end": el, "worst": ft, "n": 1, "med": med,
                      "msg": f"[{dt.datetime.fromtimestamp(t0 + el):%H:%M:%S}] SPIKE (normal {med:.1f} ms): "
                             f"cpu {g('cpu_load')}% gpu {g('gpu_load')}% cpu_temp {g('cpu_temp')}C "
                             f"ram {g('ram_used')}G swap {g('swap_used')}G vram {g('gpu_vram_used')}G ->"}
    if time.time() - last_rep > 300 and allft:
        s = sorted(allft); n = len(s)
        print(f"[{dt.datetime.now():%H:%M:%S}] 5 min: p50 {s[n//2]:.1f} ms, p99 {s[int(n*.99)]:.1f} ms, "
              f"p99.9 {s[int(n*.999)]:.1f} ms, max {s[-1]:.1f} ms ({n} quadros)", flush=True)
        allft = []; last_rep = time.time()
if ev: print(ev["msg"] + f" pior {ev['worst']:.1f} ms, {ev['n']} quadro(s)", flush=True)
print("jogo fechado, fim", flush=True)
