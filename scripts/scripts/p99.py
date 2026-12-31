#!/usr/bin/env python3
"""Frame time percentiles from a MangoHud CSV log: p50, p99, p99.9 and spike count."""
import csv, sys, glob, os
path = sys.argv[1] if len(sys.argv) > 1 else max(
    (p for p in glob.glob(os.path.expanduser("~/.local/state/temp-log/fps/*.csv")) if not p.endswith("_summary.csv")),
    key=os.path.getmtime)
ft = []
with open(path) as f:
    rows = csv.reader(f)
    for row in rows:
        if "frametime" in row:
            i = row.index("frametime"); break
    for row in rows:
        try: ft.append(float(row[i]))
        except (ValueError, IndexError): pass
ft.sort(); n = len(ft)
pct = lambda q: ft[min(n - 1, int(q * n))]
med = pct(0.5)
spikes = sum(1 for x in ft if x > 2 * med)
print(f"{os.path.basename(path)}: {n} frames")
for name, q in (("p50", .5), ("p99", .99), ("p99.9", .999)):
    print(f"  {name:6} {pct(q):6.2f} ms  ({1000/pct(q):6.1f} fps)")
print(f"  max    {ft[-1]:6.2f} ms")
print(f"  spikes (>2x median): {spikes}")
