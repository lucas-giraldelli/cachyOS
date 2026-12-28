# 2026-12-13 - Curve Optimizer Hangs at -30 and -20

The 5800X3D was undervolted with Curve Optimizer, the same offset on all 8 cores, to keep
Path of Exile 2 under 90 °C. The machine then hung twice in one day and had to be reset.

## Timeline (UTC-4)

| Time | Event |
|---|---|
| 02:21 | -30 applied by hand with `ruv.py` |
| 10:57 | `ryzen-undervolt.service` installed, still -30 |
| 12:23:01 | Last journal line. Idle, monitor off with Super+F10. Found dead ~3 h later, reset |
| 13:31 | Boot, the service applies -30 |
| 13:42 | Offset lowered to -20 |
| 18:50 | Path of Exile 2 started |
| 19:09:39 | Last journal line. Hard hang in game, reset |
| 19:13 | Boot, -20 still applied |

## Findings

- Both hangs left nothing in the journal: no MCE, no NVIDIA Xid, no kernel oops, no
  soft lockup. The log just stops. Nothing in pstore either.
- That is the usual sign of an unstable Curve Optimizer offset: a core faults before the
  kernel can write anything.
- -30 failed at idle, the classic case: a lightly loaded core boosts to its top clock on
  too little voltage. -20 lasted longer (~5.5 h) and failed under game load.
- The same offset on every core is crude. On a 5800X3D one or two cores often cannot take
  an offset the others run fine at.

## Fix

- Offset lowered to **-10** on all cores (`system/etc/systemd/system/ryzen-undervolt.service`).
- If it still hangs: disable the service for a few days to confirm the undervolt is the
  cause, then tune each core on its own (stress one core at a time, back off the one that
  fails) instead of a single all-core value.

## 2026-12-28 - Trying -15

-10 ran 8+ days without a hang, under heavy load. The service now applies **-15** on all
cores from the next boot (applied at boot, not live, so running work is not at risk).
If it hangs, go back to -10 and tune per core as planned above. If the machine hangs
right after boot, add `systemd.mask=ryzen-undervolt.service` to the kernel line in the
boot menu to start on the stock curve.
