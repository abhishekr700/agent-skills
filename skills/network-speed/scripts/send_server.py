#!/usr/bin/env python3
"""Temporary sender for ab_test.py tcp:// arms. Linux only. Exits by itself after --life seconds.

  send_server.py --bind 100.64.0.9 --allow 100.64.0.1 --life 400
The client's first line names the congestion control (cubic, bbr...). bbr needs `modprobe tcp_bbr`, and root unless it is
listed in net.ipv4.tcp_allowed_congestion_control.
"""
import argparse, os, socket, struct, threading, time

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--bind", required=True, help="address to listen on, e.g. the VPN one; not 0.0.0.0")
p.add_argument("--allow", required=True, help="the only client IP accepted")
p.add_argument("--port", type=int, default=45201)
p.add_argument("--life", type=float, default=300)
a = p.parse_args()
if a.bind in ("0.0.0.0", "::", ""):
    p.error("bind to one address, not to all of them")
CC, INFO = 13, 11  # TCP_CONGESTION, TCP_INFO
t = threading.Timer(a.life, lambda: os._exit(0))
t.daemon = True
t.start()
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind((a.bind, a.port))
s.listen(4)
print("listening", flush=True)
buf = os.urandom(1 << 18)
while True:
    c, who = s.accept()
    if who[0] != a.allow:
        c.close()
        continue
    c.settimeout(10)
    info = None
    try:
        want = c.recv(32).strip()
        c.setsockopt(socket.IPPROTO_TCP, CC, want)
        used = c.getsockopt(socket.IPPROTO_TCP, CC, 16).split(b"\0")[0].decode()
    except OSError as e:
        print("refused %r: %s (module loaded? root?)" % (want if "want" in dir() else b"", e), flush=True)
        c.close()
        continue
    try:
        while True:
            c.send(buf)
            info = c.getsockopt(socket.IPPROTO_TCP, INFO, 232)
    except OSError:
        pass
    if info:
        resent, sent = struct.unpack_from("I", info, 100)[0], struct.unpack_from("I", info, 136)[0]
        print("%s %s resent %d of %d packets (%.2f%%)" % (time.strftime("%H:%M:%S"), used, resent, sent, 100 * resent / max(sent, 1)), flush=True)
    c.close()
