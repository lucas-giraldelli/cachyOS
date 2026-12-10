# 2026-12-10 - Internet Outage the Dock Was Slow to Report

The wired internet went down, and the dock's ON/OFF item kept saying ON. Phone tethering
over USB looked like it worked, but Slack would not open.

## Timeline (UTC-4)

| Time | Event |
|---|---|
| before 11:57 | Wired internet goes down. The exact start was not recorded |
| 11:57:04 - 11:57:40 | The Ethernet link itself drops and comes back, still without internet |
| 11:58:16 | USB tethering connected |
| ~12:12 | Slack diagnosed: IPv6 works, IPv4 times out on both the cable and the phone |
| 12:14:11 | Cable disconnected in software |
| 12:17:18 | Tethering restarted on the phone, IPv4 and Slack work again |
| 13:51 | Cable reconnected at low route priority and watched |
| 14:08 | Wired internet back (3 probes in a row) |

## Causes

1. **Wired outage.** The router answered, nothing past it did. A crew was working on the
   utility poles in the street, the probable cause, not confirmed with the provider.
2. **Tethering without IPv4.** The phone handed out an IPv4 address but forwarded only
   IPv6. `slack.com` has no IPv6 address, so Slack failed while other sites worked.
3. **Dead cable preferred.** The wired IPv4 route (metric 20100) beat the tethered one
   (20101).
4. **Slow ON/OFF.** The dock read `nmcli networking connectivity`, which returns a cached
   answer that NetworkManager refreshes every 300 s by default. It also says `full` when
   only IPv6 works.

## Fix

In the `smart-shell` repo (`shell/services/Network.qml`):

- The dock probes IPv4 itself every 10 s, and every 3 s once a check fails. Three failures
  in a row mean offline, about 20 s.
- It notifies when the internet goes down (the popup stays on screen) and when it is back,
  with how long it was out.

Tested by forcing the probe to fail and recover: detected in under 24 s, and the recovery
was logged. A real outage has not been tested yet.

## If it happens again

Compare the protocols. If only `-6` answers, restart tethering on the phone:

```
curl -4 -sI -m 5 https://www.google.com | head -1
curl -6 -sI -m 5 https://www.google.com | head -1
```

Take the dead cable out of the route without unplugging it, then put it back:

```
nmcli device disconnect enp8s0
nmcli device connect enp8s0
```
