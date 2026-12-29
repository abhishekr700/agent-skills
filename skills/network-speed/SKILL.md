---
name: network-speed
description: Diagnose slow, buffering or unstable transfers and streams between machines (Tailscale, tunnels, proxies, home broadband), using per-leg and alternating speed tests.
---

# Network speed debugging

Goal: name the leg and the cause that limit a transfer, with evidence, then prove a fix beats what is there now.

## 1. Pin down the need
- What fails, and when? For video, get the average and peak bitrate (`ffprobe`, or the size of 6 s segments). "Fast enough" means
  staying above the **peak**, second by second. An average hides the dips that cause buffering.
- Rule out the server first: is it transcoding, at what speed, and is hardware acceleration really working?

## 2. Map the path
Draw every hop, and mark where each TCP connection starts and ends. Each proxy or tunnel endpoint ends one connection and
starts another, so each leg has its own sender, and only that sender's settings matter.
- Tailscale: `tailscale status` / `tailscale ping`. `relay` or `DERP` means a shared, slow relay (we saw about 23 Mbit/s). The
  first pings often use the relay before going direct, so send several.
- Host unreachable? Check for an expired key before anything else. After fixing it, `tailscaled` may still need a restart.
- Are the test machine and the server on the same internet line? Compare public IPs before blaming other traffic.

## 3. Measure each leg on its own
One stream and then 4 streams, one test at a time, printing speed per second.

| Pattern | Likely meaning |
|---|---|
| 1 stream slow, 4 streams fast | Packet loss or distance limits each connection; capacity is fine. BBR may help |
| Both slow and flat at one number | A cap: relay, ISP shaping or slow link. BBR won't help |
| Sawtooth: climbs, halves, climbs | cubic reacting to loss |
| Zero for seconds | A stall. Run `hop_probe.py` alongside to find the hop |
| Ping and small transfers fine, bulk TCP ~0 or stalls after a few KB, whatever the signal | MTU black hole / broken PMTUD (PPPoE, double-NAT, VPN/tunnel, GRE). See MTU facts |
| Fast in tests, bad in use | Different path or protocol (HTTP/3?), transcoding, or the player |

Playback itself is bursty: zeros can be a full buffer. Judge playback by watching it.

## 4. Compare fixes with alternating runs
Conditions change by the hour, so never compare "before" with "after" from different times. Use `scripts/ab_test.py`: random
order in each pair, 20+ pairs, then a second session. One round once made us blame the wrong component.
- Test the real path (same proxy, same network namespace) where possible.
- Decide on time below the needed bitrate, and on stalls, not only on the mean. No clear difference is a valid result: say so.

## 5. BBR facts
- Only the **sender** of a leg needs it. Receivers, and legs inside a LAN, don't.
- Trial it per connection with `scripts/send_server.py` before changing any default. Report resent packets: 5-13% was the price of
  BBR on one line.
- It does not apply to HTTP/3 (QUIC) or to programs with their own TCP stack (newt and `tailscale serve` appear to have one).
- Containers have their own setting, copied when their network namespace is created. Running ones keep the old value until
  restarted, or until set with `nsenter -t <pid> -n sysctl -w net.ipv4.tcp_congestion_control=bbr`.
- LXC and Docker need the `tcp_bbr` module loaded on the host.

## 6. MTU facts
- Tell: ping works (0% loss), a 2 MB download and TLS handshakes work, but sustained downloads (speed test, `docker pull`) sit at
  ~0 Mbit/s. Full-size frames are dropped and the ICMP "fragmentation needed" never returns, so TCP resends full-size segments forever.
- Diagnose with a Don't-Fragment sweep (payload = MTU - 28): `ping -M do -s 1472 <host>` (1500), then `-s 1372` (1400), `-s 1272`
  (1300). Path MTU is between the last pass and the first fail. Do it from the host that stalls.
- Fix: put the interface MTU below the path MTU: `ip link set wlan0 mtu 1400` (instant). Persist it in the profile
  (`nmcli con modify <profile> 802-11-wireless.mtu 1400`) and on any fallback profile. With control of the gateway, clamp MSS there instead.
- Seen: Pi 4 on Wi-Fi at -26 dBm, behind double-NAT (OpenWrt WAN on the ISP router's LAN): 1500 failed, 1400 passed, MTU 1400 gave ~35 Mbit/s.

## 7. Testing a candidate Wi-Fi without cutting the live link
- Add a second managed interface on the same radio: `iw dev wlan0 interface add wlan1 type managed`. Join the candidate there with a
  cloned NM profile and send only the test traffic over it.
- Caveat: policy-routing one interface is error-prone. Source-address/route mismatches and re-resolved DNS gave false 0 Mbit/s.
  The only trustworthy number came from the real switch on the primary interface, with an auto-revert timer (`safe-remote-change`).

## 8. Safety
- Get the user's OK before changing live settings, loading modules or restarting anything, and check that nobody is using the service.
- Temporary changes on a remote host: set an automatic undo first. Use the `safe-remote-change` skill.
- Test ports: bind to the VPN address, allow one source IP, and let them expire. Confirm they are closed.
- Full-speed tests move gigabytes: 40 runs of 6 s at 200 Mbit/s is about 6 GB. Say so on metered lines.

## 9. Finish
- Check the real use end to end, and confirm which route it took.
- Record: the need, the path, results per leg, test times **from logs**, limits, and how to undo it.

## Scripts
Python 3 standard library only. Run each with `-h`. To run one on a server without copying it: `ssh host 'python3 - ARGS' < script.py`.
- `scripts/ab_test.py`: alternating single-connection download tests over http, https or tcp, with statistics.
- `scripts/send_server.py`: temporary sender where the client picks cubic or bbr; reports resent packets. Linux only.
- `scripts/hop_probe.py`: pings several hops at once, per second, to locate loss or stalls. Linux only.
