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

## Per-core starting point

The CPU's factory per-core ranking (CPPC, the "stars" in Ryzen Master) is readable at
`/sys/devices/system/cpu/cpu*/cpufreq/amd_pstate_prefcore_ranking` (threads 8-15 are cores 0-7):

| Core | 2 | 6 | 1 | 0 | 5 | 4 | 3 | 7 |
|---|---|---|---|---|---|---|---|---|
| Ranking | 196 | 196 | 191 | 186 | 181 | 176 | 171 | 166 |

The top cores (2, 6) get light and game threads and sit at peak boost most, so they are the
usual first to fail with an aggressive offset; the bottom ones (7, 3) usually take more.
A tendency, not a rule: per-core testing decides. Apply live with `undervolt` (fish), e.g.
`undervolt 20 2=10 6=10`.

The service is now written by `undervolt --save` / `--boot` (`scripts/undervolt.py`, which
it installs to `/usr/local/lib/ryzen-undervolt/undervolt.py` and runs at boot with the saved
values). `ruv.py` is no longer used.

## 2026-12-28 - Trying cores 3 and 7 at -20 (live only)

-15 on all cores ran ~2 h clean (gaming included, no MCE). From ~17:25 the two lowest-ranked cores
(3 and 7) run at -20 live (`undervolt 15 7=20 3=20`); the boot value stays -15 everywhere. If it runs a
few days clean with games and agents, save it with `--save`. A hang means one of those two cores:
back it to -15. `~/.local/state/temp-log/blackbox/` (2 s rows, synced to disk) shows the seconds before a
hang: which core was busy and at what clock.

## 2026-12-29 - 3 and 7 saved at -20, trying 4 and 5 at -17 (live only)

Cores 3 and 7 ran ~9 h clean at -20 (17:25 to 02:15), including 3.5 h of Far Far West alongside
agent Godot test runs (load ~10, Tccd1 ~88 °C average). Saved as the boot value:
`undervolt 15 3=20 7=20`. Steps are any whole number 0-30 (no decimals); from here cores move 2 at
a time. Per-core logging (`cores-2026-12.csv`, 375 min) matched the factory ranking: cores 2 and 6
spend over half of the time at peak clock (~4.54 GHz), often at light load, so they stay at -15. Cores
4 and 5 look like 3 and 7 (little use, ~20 % of minutes at peak) and are next: from 02:16 they run at
-17 live (`undervolt 4=17 5=17`). A hang now points at 4 or 5; reboot returns to the saved values.

## 2026-12-30 - 4 and 5 saved at -17

Cores 4 and 5 ran ~22 h clean at -17 across a reboot (work, agent Godot runs, and a ~2 h Far Far
West session at load ~9 with Tccd1 averaging 86 °C). Saved as the boot value: 0/1/2/6 at -15, 4/5 at
-17, 3/7 at -20. The favourite cores (2 and 6) stay at -15; the next candidates are 0 and 1.

## 2026-12-30 - Trying 0 and 1 at -17 (live only)

From 11:07 cores 0 and 1 run at -17 live (`undervolt 0=17 1=17`); boot stays 0/1/2/6 -15, 4/5 -17, 3/7 -20.
Overnight before this: 23 h up, no MCE; one `godot --headless --import` SIGSEGV (SEGV_MAPERR) at 01:30,
taken as a Godot bug since nothing else crashed and the machine stayed up. If Godot crashes recur, suspect
the CPU. A hang now points at 0 or 1, which reach peak clock more often than 3/4/5/7.

## 2026-12-31 - 0 and 1 saved at -17

Cores 0 and 1 ran ~8 h clean at -17 on 2026-12-30 (including 1.5 h of Far Far West with agent C++
builds alongside); every crash that day was an agent's own test binary, each failing at the same address
on different cores. The live value was lost when the PC was rebooted to install the niche exhaust fan,
then applied and saved again: boot is now 17 on all cores, 2 and 6 (the favourites) at -15, 3 and 7 at -20.
