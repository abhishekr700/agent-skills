#!/usr/bin/env python3
"""Ping several hops at once and show replies per second, to see which hop drops out during a stall. Linux only.

  hop_probe.py --secs 50 router=192.168.1.1 isp=203.0.113.1 server=100.64.0.9
Run it alongside a transfer. A hop with no replies at all may just block ping.
"""
import argparse, collections, re, subprocess, threading, time

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("hop", nargs="+", metavar="NAME=IP")
p.add_argument("--secs", type=int, default=30)
a = p.parse_args()
hops, out, t0 = dict(h.split("=", 1) for h in a.hop), {}, int(time.time())
print("start", time.strftime("%Y-%m-%d %H:%M:%S %Z"))


def probe(name, ip):
    r = subprocess.run(["ping", "-n", "-D", "-i", "0.2", "-w", str(a.secs), "-W", "1", ip], capture_output=True, text=True)
    got = collections.defaultdict(list)
    for m in re.finditer(r"\[(\d+)\.\d+\] \d+ bytes.*?time=([\d.]+)", r.stdout):
        got[int(m[1]) - t0].append(float(m[2]))
    loss = re.search(r"([\d.]+)% packet loss", r.stdout)
    out[name] = got, loss[1] if loss else None, r.stderr.strip()


ts = [threading.Thread(target=probe, args=h) for h in hops.items()]
[t.start() for t in ts]
[t.join() for t in ts]
for n in hops:
    got, loss, err = out[n]
    v = sorted(x for l in got.values() for x in l)
    if not v:
        print("%-12s no replies %s" % (n, err))
        continue
    print("%-12s loss %s%%, ms: median %.1f p95 %.1f max %.1f" % (n, loss, v[len(v) // 2], v[int(len(v) * .95)], v[-1]))
    print("  replies/s:", " ".join(str(len(got.get(i, []))) for i in range(a.secs)))
