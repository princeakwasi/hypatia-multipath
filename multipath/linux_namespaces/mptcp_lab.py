import subprocess, time, json, threading, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
from lab import NS, schedule
SRV = r'''
import socket, sys, time, json
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM, 262); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("0.0.0.0", 6000)); s.listen(1); c, _ = s.accept(); buf = b""; got = []
c.settimeout(25)
try:
    while True:
        d = c.recv(4096)
        if not d: break
        buf += d
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1); i, ts = line.decode().split(","); got.append((int(i), time.time() - float(ts)))
except Exception as e: pass
json.dump(got, open(sys.argv[1], "w"))
'''
CLI = r'''
import socket, sys, time
t0 = float(sys.argv[1]); proto = int(sys.argv[2])
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM, proto); s.connect(("10.1.5.2", 6000))
s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
for i in range(200):
    t = t0 + i * 0.1
    while time.time() < t: time.sleep(0.0005)
    s.sendall(f"{i},{time.time()}\n".encode())
time.sleep(3); s.close()
'''
def setup_mptcp():
    for n in ("A", "B"):
        subprocess.run(["ip", "-n", n, "mptcp", "endpoint", "flush"])
        subprocess.run(["ip", "-n", n, "mptcp", "limits", "set", "subflow", "4", "add_addr_accepted", "4"])
    subprocess.run(["ip", "-n", "A", "mptcp", "endpoint", "add", "10.2.0.1", "dev", "p2h0a", "subflow"])
    subprocess.run(["ip", "-n", "B", "mptcp", "endpoint", "add", "10.2.5.2", "dev", "p2h5b", "signal"])
def run(tag, proto, outages):
    open("/tmp/srv.py", "w").write(SRV); open("/tmp/cli.py", "w").write(CLI)
    out = os.path.join(HERE, f"{tag}.json")
    srv = subprocess.Popen(NS("B", "python3", "/tmp/srv.py", out)); time.sleep(0.5)
    t0 = time.time() + 1.5
    schedule(t0, outages)
    cli = subprocess.Popen(NS("A", "python3", "/tmp/cli.py", str(t0), str(proto)))
    time.sleep(1.0)
    sub = subprocess.run(["ip", "netns", "exec", "A", "ss", "-tniH", "state", "established"], capture_output=True, text=True).stdout
    cli.wait(); srv.wait()
    got = json.load(open(out)); d = [x[1] * 1000 for x in got]
    return len(got), max(d), sorted(d)[len(d) // 2], sum(1 for x in d if x > 50), sub.count("10.2.")
if __name__ == "__main__":
    setup_mptcp()
    for L in (1, 2):
        o = [("p1", 5.0, 5.0 + L)]
        for name, proto in (("tcp", 6), ("mptcp", 262)):
            n, mx, med, late, p2sub = run(f"{name}_L{L}", proto, o)
            print(f"{name:5s} outage {L}s: delivered {n}/200, max delay {mx:.0f} ms, median {med:.2f} ms, late(>50ms) {late}, subflows via path2 seen: {p2sub}", flush=True)
