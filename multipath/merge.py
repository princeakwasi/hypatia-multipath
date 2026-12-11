# merged fstate: destinations in P2SET use path-2 network, others the full network
import sys, os, shutil
A, P2, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
P2SET = {int(x) for x in sys.argv[4].split(",")}
sub = "dynamic_state_100ms_for_20s"
os.makedirs(OUT, exist_ok=True)
NSAT = 625
# interface numbering of the FULL network (A), as satgen assigns it
nisl = [0] * NSAT; ifm = {}
for l in open(os.path.join(A, "isls.txt")):
    a, b = map(int, l.split())
    ifm[(a, b)] = nisl[a]; ifm[(b, a)] = nisl[b]; nisl[a] += 1; nisl[b] += 1
def remap(line):
    cur, dst, nh, myif, nxif = map(int, line.strip().split(","))
    if nh != -1:
        if cur < NSAT and nh < NSAT: myif, nxif = ifm[(cur, nh)], ifm[(nh, cur)]
        elif cur < NSAT: myif, nxif = nisl[cur], 0
        else: myif, nxif = 0, nisl[nh]
    return f"{cur},{dst},{nh},{myif},{nxif}\n"
for f in ("tles.txt", "isls.txt", "ground_stations.txt", "gsl_interfaces_info.txt", "description.txt"):
    shutil.copy(os.path.join(A, f), OUT)
os.makedirs(os.path.join(OUT, sub), exist_ok=True)
names = set(os.listdir(os.path.join(A, sub))) | {f for f in os.listdir(os.path.join(P2, sub)) if f.startswith("fstate_")}
for f in sorted(names):
    src = os.path.join(A, sub, f)
    if not f.startswith("fstate_"):
        shutil.copy(src, os.path.join(OUT, sub, f)); continue
    keep = [l for l in open(src) if int(l.split(",")[1]) not in P2SET] if os.path.exists(src) else []
    p2f = os.path.join(P2, sub, f)
    if os.path.exists(p2f):
        keep += [remap(l) for l in open(p2f) if int(l.split(",")[1]) in P2SET]
    open(os.path.join(OUT, sub, f), "w").writelines(keep)
print("merged", len(os.listdir(os.path.join(OUT, sub))), "files")
