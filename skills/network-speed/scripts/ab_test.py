#!/usr/bin/env python3
"""Alternating single-connection download tests between two or more options.

  ab_test.py --arm old=http://10.0.0.5:8096/big.js --arm new=http://100.64.0.9:8096/big.js --need 46 --need 68
  ab_test.py --arm cubic=tcp://100.64.0.9:45201/cubic --arm bbr=tcp://100.64.0.9:45201/bbr
  ab_test.py --arm a=URL --arm b=URL --pre a='ssh h set-a' --pre b='ssh h set-b' --restore 'ssh h set-a'

The first arm is the baseline. http(s) needs a static file with a Content-Length, ideally over 200 KB; it is requested
repeatedly on one connection. tcp:// talks to send_server.py. A failed run is reported, never dropped silently.
"""
import argparse, ctypes, json, os, random, signal, socket, ssl, statistics as st, subprocess, sys, time
from urllib.parse import urlsplit

AHEAD = 32 << 20  # bytes of responses to keep requested, so the server never runs out of work


def connect(u):
    port = u.port or {"http": 80, "https": 443}[u.scheme]
    s = socket.create_connection((u.hostname, port), 8)
    if u.scheme == "https":
        c = ssl.create_default_context()
        c.set_alpn_protocols(["http/1.1"])
        s = c.wrap_socket(s, server_hostname=u.hostname)
    return s


def run(url, secs):
    u = urlsplit(url)
    s = connect(u)
    size, asked, got = 0, 1, 0
    if u.scheme == "tcp":
        s.sendall(u.path.strip("/").encode() + b"\n")
    else:
        req = ("GET %s HTTP/1.1\r\nHost: %s\r\nAccept-Encoding: identity\r\n\r\n"
               % ((u.path or "/") + ("?" + u.query if u.query else ""), u.netloc)).encode()
        s.sendall(req)
    s.settimeout(0.5)
    per, head, t = [0] * secs, b"", time.time()
    while time.time() - t < secs:
        try:
            d = s.recv(1 << 18)
        except (socket.timeout, TimeoutError, ssl.SSLWantReadError):
            continue
        if not d:
            raise RuntimeError("server closed the connection after %.1fs" % (time.time() - t))
        i = int(time.time() - t)
        if i < secs:
            per[i] += len(d)
        got += len(d)
        if u.scheme == "tcp":
            continue
        if not size:
            head += d
            if b"\r\n\r\n" not in head:
                continue
            lines = head.split(b"\r\n\r\n")[0].decode("latin1").split("\r\n")
            if lines[0].split()[1] != "200":
                raise RuntimeError("got '%s', need a plain 200 (login page or redirect?)" % lines[0])
            size = next((int(l.split(":")[1]) for l in lines if l.lower().startswith("content-length:")), 0)
            if not size:
                raise RuntimeError("no Content-Length, pick a static file")
        n = (AHEAD - (asked * size - got)) // size
        n = min(n, 200)
        if n > 0:
            s.sendall(req * n)
            asked += n
    s.close()
    return [b * 8 / 1e6 for b in per]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--arm", action="append", required=True, metavar="NAME=URL")
    p.add_argument("--pre", action="append", default=[], metavar="NAME=CMD", help="shell command to run before that arm")
    p.add_argument("--restore", help="shell command always run at the end")
    p.add_argument("--pairs", type=int, default=20)
    p.add_argument("--secs", type=int, default=6)
    p.add_argument("--need", type=float, action="append", default=[], help="Mbit/s the use needs; repeatable")
    p.add_argument("--netns-pid", type=int, help="run inside this process's network namespace (root, Linux)")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--json", help="save every run here")
    a = p.parse_args()
    arms = dict(x.split("=", 1) for x in a.arm)
    pre = dict(x.split("=", 1) for x in a.pre)
    if len(arms) < 2 or a.secs < 2 or set(pre) - set(arms):
        p.error("need two or more differently named arms, --secs of 2+, and --pre names that match an arm")
    if a.netns_pid:
        fd = os.open("/proc/%d/ns/net" % a.netns_pid, os.O_RDONLY)
        if ctypes.CDLL(None, use_errno=True).setns(fd, 0x40000000):
            sys.exit("could not enter the network namespace: " + os.strerror(ctypes.get_errno()))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("terminated"))
    rng, rows, errs = random.Random(a.seed), [], {m: 0 for m in arms}
    print("start", time.strftime("%Y-%m-%d %H:%M:%S %Z"), flush=True)
    try:
        for n in range(a.pairs):
            order = list(arms)
            rng.shuffle(order)
            for m in order:
                if m in pre:
                    subprocess.run(pre[m], shell=True, check=True, timeout=60, stdout=subprocess.DEVNULL)
                try:
                    v = run(arms[m], a.secs)
                    rows.append((n, m, v))
                    print("%3d %-10s avg %4.0f | %s" % (n + 1, m, st.mean(v), " ".join("%.0f" % x for x in v)), flush=True)
                except (OSError, RuntimeError) as e:
                    errs[m] += 1
                    print("%3d %-10s FAILED: %s" % (n + 1, m, e), flush=True)
                time.sleep(0.5)
    finally:
        if a.restore:
            r = subprocess.run(a.restore, shell=True)
            print("restore command", "ok" if r.returncode == 0 else "FAILED, restore by hand", flush=True)
        if a.json:
            with open(a.json, "w") as f:
                json.dump(rows, f)
    print("end  ", time.strftime("%Y-%m-%d %H:%M:%S %Z"))
    print("\nMbit/s. Per-second figures leave out the first second of each run.")
    avg = {m: {n: st.mean(v) for n, k, v in rows if k == m} for m in arms}
    for m in arms:
        x = sorted(avg[m].values())
        if not x:
            print("%-10s no successful runs, %d failed" % (m, errs[m]))
            continue
        sec = sorted(y for _, k, v in rows if k == m for y in v[1:])
        print("%-10s n=%d failed=%d mean %.0f median %.0f sd %.0f min %.0f max %.0f | lowest second %.0f, p5 %.0f%s" % (
            m, len(x), errs[m], st.mean(x), st.median(x), st.stdev(x) if len(x) > 1 else 0, x[0], x[-1], sec[0],
            sec[int(len(sec) * .05)],
            "".join(", under %g: %.0f%%" % (q, 100 * sum(y < q for y in sec) / len(sec)) for q in a.need)))
    base = next(iter(arms))
    for m in list(arms)[1:]:
        d = [avg[m][n] - avg[base][n] for n in avg[m] if n in avg[base]]
        if len(d) < 5:
            print("%s vs %s: too few pairs to compare" % (m, base))
            continue
        r, obs, k = random.Random(1), abs(sum(d)), 20000
        pv = (1 + sum(abs(sum(x if r.random() < .5 else -x for x in d)) >= obs - 1e-9 for _ in range(k))) / (k + 1)
        bs = sorted(st.mean(r.choices(d, k=len(d))) for _ in range(5000))
        print("%s vs %s: faster in %d of %d pairs, mean difference %+.0f (95%% CI %+.0f to %+.0f), p=%.4f" % (
            m, base, sum(x > 0 for x in d), len(d), st.mean(d), bs[125], bs[4874], pv))


if __name__ == "__main__":
    main()
