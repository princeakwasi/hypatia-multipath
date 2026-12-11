import sys, os
net, src, dst = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
d = os.path.join(net, "dynamic_state_100ms_for_20s")
state, prev, start = {}, None, 0
for t in range(0, 20_000_000_000, 100_000_000):
    f = os.path.join(d, f"fstate_{t}.txt")
    if os.path.exists(f):
        for line in open(f):
            a, b, nh = line.strip().split(",")[:3]
            state[(int(a), int(b))] = int(nh)
    path, node = [src], src
    while node != dst and len(path) < 50:
        node = state.get((node, dst), -1); path.append(node)
        if node == -1: break
    if path != prev:
        if prev: print(f"{start/1e9:5.1f}s - {t/1e9:5.1f}s: {prev}")
        prev, start = path, t
print(f"{start/1e9:5.1f}s - 20.0s: {prev}")
