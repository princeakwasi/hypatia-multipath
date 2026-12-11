# Load test: background UDP traffic from the same sender (644 -> 643, shares only the sender's ground uplink)
import statistics as st, sys, os
from run_exp import run, udp_stats
BG_DST = 643
def stats(d, ids):
    s, r = udp_stats(d, ids)
    return s, r
rows = []
for bg in (0, 5, 9, 9.7, 9.9):
    res = {}
    for name, bursts in (("both", [(644, 708), (644, 726)]), ("p1", [(644, 708)]), ("p2", [(644, 726)])):
        allb = bursts + ([(644, BG_DST)] if bg else [])
        d = f"load_bg{bg}_{name}"
        from run_exp import config, RUNS
        dd = config(d, mode="udp", bursts=allb)
        if bg:   # set background rate
            lines = open(dd + "/udp_burst_schedule.csv").read().splitlines()
            lines[-1] = lines[-1].replace(",0.12,", f",{bg},")
            open(dd + "/udp_burst_schedule.csv", "w").write("\n".join(lines) + "\n")
        import subprocess, os
        from run_exp import SIM, PY
        r = subprocess.run([PY, "./waf", "--run", f"main_satnet --run_dir={dd}"], cwd=SIM, capture_output=True, text=True)
        if r.returncode: print(r.stdout[-1500:]); sys.exit(1)
        s, rcv = udp_stats(dd, len(bursts))
        res[name] = (s, rcv)
    n = 199
    def lat(s, r, b, i): return (r[(b, i)] - s[(b, i)]) / 1e6 if (b, i) in r else None
    sB, rB = res["both"]; s1, r1 = res["p1"]; s2, r2 = res["p2"]
    one_lost = sum(1 for i in range(n) if (0, i) not in r1)
    sep_lost = sum(1 for i in range(n) if (0, i) not in r1 and (0, i) not in r2)
    sim_lost = sum(1 for i in range(n) if (0, i) not in rB and (1, i) not in rB)
    def first(pairs):
        v = [min(x for x in p if x is not None) for p in pairs if any(x is not None for x in p)]
        return st.mean(v), max(v)
    sep_mean, sep_max = first([(lat(s1, r1, 0, i), lat(s2, r2, 0, i)) for i in range(n)])
    sim_mean, sim_max = first([(lat(sB, rB, 0, i), lat(sB, rB, 1, i)) for i in range(n)])
    one = [lat(s1, r1, 0, i) for i in range(n) if (0, i) in r1]
    row = (bg, one_lost, round(st.mean(one), 2), sep_lost, round(sep_mean, 2), round(sep_max, 2), sim_lost, round(sim_mean, 2), round(sim_max, 2))
    print(*row, sep="\t", flush=True); rows.append(row)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "load_results.tsv"), "w").write("bg_mbit\tone_lost\tone_mean_ms\tsep_lost\tsep_mean_ms\tsep_max_ms\tsim_lost\tsim_mean_ms\tsim_max_ms\n" + "\n".join("\t".join(map(str, r)) for r in rows) + "\n")
