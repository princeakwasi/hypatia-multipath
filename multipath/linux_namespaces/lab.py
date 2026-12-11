import subprocess, sys, time, threading, json, os, socket, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
NS = lambda n, *c: ["ip", "netns", "exec", n, *c]
# outage = the link drops everything in both directions (blackhole routes, so nothing else changes)
LINK = {"p1": [("s139", "10.1.5.0/24", "10.1.2.2"), ("s138", "10.1.0.0/24", "10.1.2.1")],
        "p2": [("s382", "10.2.5.0/24", "10.2.2.2"), ("s383", "10.2.0.0/24", "10.2.2.1")]}
def setlink(which, state):
    for node, net, via in LINK[which]:
        if state == "down": subprocess.run(["ip", "-n", node, "route", "replace", "blackhole", net])
        else: subprocess.run(["ip", "-n", node, "route", "replace", net, "via", via])
def schedule(t0, outages):
    for which, st_s, en_s in outages:
        threading.Timer(max(0, t0 + st_s - time.time()), setlink, (which, "down")).start()
        threading.Timer(max(0, t0 + en_s - time.time()), setlink, (which, "up")).start()

RECV = r'''
import socket, sys, time, json
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("0.0.0.0", 5000)); s.settimeout(1.0)
end = float(sys.argv[1]); got = []
while time.time() < end:
    try: d, a = s.recvfrom(100); got.append((d.decode(), a[0], time.time()))
    except socket.timeout: pass
json.dump(got, open(sys.argv[2], "w"))
'''
SEND = r'''
import socket, sys, time
t0 = float(sys.argv[1]); dsts = sys.argv[2].split(",")
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
for i in range(200):
    t = t0 + i * 0.1
    while time.time() < t: time.sleep(0.0005)
    for k, d in enumerate(dsts):
        try: s.sendto(f"{i},{k},{time.time()}".encode(), (d, 5000))
        except OSError: pass
'''
def udp(tag, dsts, outages):
    open("/tmp/r.py", "w").write(RECV); open("/tmp/s.py", "w").write(SEND)
    t0 = time.time() + 1.0; end = t0 + 21
    out = os.path.join(HERE, f"{tag}.json")
    r = subprocess.Popen(NS("B", "python3", "/tmp/r.py", str(end), out))
    schedule(t0, outages)
    subprocess.run(NS("A", "python3", "/tmp/s.py", str(t0), ",".join(dsts)))
    r.wait()
    got = json.load(open(out))
    seqs = {}
    for msg, src, tr in got:
        i, k, ts = msg.split(","); seqs.setdefault(int(i), []).append((int(k), tr - float(ts)))
    lost_any = 200 - len(seqs)
    lost_p1 = 200 - len({i for i, v in seqs.items() if any(k == 0 for k, _ in v)})
    dup = sum(1 for v in seqs.values() if len(v) > 1)
    return lost_p1, lost_any, dup

if __name__ == "__main__":
    S = 5.0
    rows = []
    for L in (0.1, 0.5, 1, 2, 5):
        o = [("p1", S, S + L)]
        a = udp(f"one_L{L}", ["10.1.5.2"], o)
        b = udp(f"two_L{L}", ["10.1.5.2", "10.2.5.2"], o)
        rows.append(("len", L, a[1], b[1], b[2])); print("len", L, "one-path lost", a[1], "| two-path lost", b[1], "dups", b[2], flush=True)
    for st0 in (5.0, 5.5, 6.0, 7.0):
        o = [("p1", S, S + 1), ("p2", st0, st0 + 1)]
        b = udp(f"ovl_{st0}", ["10.1.5.2", "10.2.5.2"], o)
        rows.append(("ovl", st0, None, b[1], b[2])); print("overlap p2 start", st0, "| two-path lost", b[1], flush=True)
    json.dump(rows, open(os.path.join(HERE, "udp_results.json"), "w"))
