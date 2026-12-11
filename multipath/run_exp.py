import os, subprocess, sys, csv, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.join(os.path.dirname(HERE), "ns3-sat-sim", "simulator")
PY = os.environ.get("WAF_PYTHON", "python3")      # waf needs Python <= 3.11
RUNS = os.path.join(HERE, "runs")
NET = "mp_merged"
P1, P2 = "139-138", "382-383"           # outage links on path 1 / path 2
S = 1_000_000_000

def config(name, mode, pairs=None, bursts=None):
    d = f"{RUNS}/{name}"; os.makedirs(d + "/logs_ns3", exist_ok=True)
    c = f"""simulation_end_time_ns=20000000000
simulation_seed=123456789
satellite_network_dir="../../gen/{NET}"
satellite_network_routes_dir="../../gen/{NET}/dynamic_state_100ms_for_20s"
dynamic_state_update_interval_ns=100000000
isl_data_rate_megabit_per_s=10.0
gsl_data_rate_megabit_per_s=10.0
isl_max_queue_size_pkts=100
gsl_max_queue_size_pkts=100
enable_isl_utilization_tracking=true
isl_utilization_tracking_interval_ns=20000000000
tcp_socket_type=TcpNewReno
"""
    if mode == "ping":
        c += f"enable_pingmesh_scheduler=true\npingmesh_interval_ns=100000000\npingmesh_endpoint_pairs=set({','.join(pairs)})\n"
    else:
        c += f"enable_udp_burst_scheduler=true\nudp_burst_schedule_filename=\"udp_burst_schedule.csv\"\nudp_burst_enable_logging_for_udp_burst_ids=set({','.join(str(i) for i in range(len(bursts)))})\n"
        with open(d + "/udp_burst_schedule.csv", "w") as f:
            for i, (a, b) in enumerate(bursts):
                f.write(f"{i},{a},{b},0.12,0,19900000000,,\n")
    open(d + "/config_ns3.properties", "w").write(c)
    return d

def run(name, outages, **kw):
    d = config(name, **kw)
    env = dict(os.environ, OUTAGES=";".join(outages))
    r = subprocess.run([PY, "./waf", "--run", f"main_satnet --run_dir={d}"], cwd=SIM, env=env, capture_output=True, text=True)
    open(d + "/logs_ns3/console.txt", "w").write(r.stdout + r.stderr)
    if r.returncode != 0: print(r.stdout[-2000:], r.stderr[-2000:]); sys.exit(1)
    n_out = r.stdout.count(">> OUTAGE")
    return d, n_out

def ping_stats(d):
    res = {}
    for l in open(d + "/logs_ns3/pingmesh.csv"):
        x = l.strip().split(",")
        res.setdefault((x[0], x[1]), {})[int(x[2])] = (float(x[8]) / 1e6 if x[9] == "YES" else None)
    return res

def udp_stats(d, nb):
    sent, recv = {}, {}
    for b in range(nb):
        for l in open(f"{d}/logs_ns3/udp_burst_{b}_outgoing.csv"):
            _, seq, t = l.strip().split(","); sent[(b, int(seq))] = int(t)
        for l in open(f"{d}/logs_ns3/udp_burst_{b}_incoming.csv"):
            _, seq, t = l.strip().split(","); recv[(b, int(seq))] = int(t)
    return sent, recv

def isl_load(d):
    tot = 0.0; dirs = 0
    for l in open(d + "/logs_ns3/isl_utilization.csv"):
        u = float(l.strip().split(",")[4])
        if u > 0: tot += u; dirs += 1
    return dirs, tot

if __name__ == "__main__":
    P1PAIR, P2PAIR = "644->708", "725->726"
    conds = [("base", [])]
    for L in (100, 500, 1000, 2000, 5000):
        conds.append((f"len{L}", [f"{P1}:{5*S}:{5*S + L*1_000_000}"]))
    for st0 in (5000, 5500, 6000, 7000):
        conds.append((f"ovl{st0}", [f"{P1}:{5*S}:{6*S}", f"{P2}:{st0*1_000_000}:{st0*1_000_000 + S}"]))
    only = sys.argv[1:] or None
    out = open(os.path.join(HERE, "results.csv"), "a")
    for tag, outs in conds:
        if only and tag not in only: continue
        # ---- ping: true multipath (one sim) vs separate runs
        dB, nB = run(f"{tag}_ping_both", outs, mode="ping", pairs=[P1PAIR, P2PAIR])
        d1, _ = run(f"{tag}_ping_p1", outs, mode="ping", pairs=[P1PAIR])
        d2, _ = run(f"{tag}_ping_p2", outs, mode="ping", pairs=[P2PAIR])
        b = ping_stats(dB); s1 = ping_stats(d1)[("644", "708")]; s2 = ping_stats(d2)[("725", "726")]
        b1, b2 = b[("644", "708")], b[("725", "726")]
        def comb(x, y):
            lost = sum(1 for i in x if x[i] is None and y.get(i) is None)
            first = [min(v for v in (x[i], y.get(i)) if v is not None) for i in x if not (x[i] is None and y.get(i) is None)]
            return lost, st.mean(first)
        lb, rb = comb(b1, b2); ls, rs = comb(s1, s2)
        lone = sum(1 for v in b1.values() if v is None)
        rtt1 = st.mean(v for v in b1.values() if v is not None); rtt2 = st.mean(v for v in b2.values() if v is not None)
        ldB = isl_load(dB); ld1 = isl_load(d1); ld2 = isl_load(d2)
        # ---- udp one-way, shared sender 644
        uB, _ = run(f"{tag}_udp_both", outs, mode="udp", bursts=[(644, 708), (644, 726)])
        sentB, recvB = udp_stats(uB, 2)
        n = len([k for k in sentB if k[0] == 0])
        u_lone = sum(1 for i in range(n) if (0, i) not in recvB)
        u_lboth = sum(1 for i in range(n) if (0, i) not in recvB and (1, i) not in recvB)
        lat0 = st.mean((recvB[(0, i)] - sentB[(0, i)]) / 1e6 for i in range(n) if (0, i) in recvB)
        lat1 = st.mean((recvB[(1, i)] - sentB[(1, i)]) / 1e6 for i in range(n) if (1, i) in recvB)
        first = st.mean(min((recvB[(b_, i)] - sentB[(b_, i)]) / 1e6 for b_ in (0, 1) if (b_, i) in recvB) for i in range(n) if (0, i) in recvB or (1, i) in recvB)
        gap = st.mean((sentB[(1, i)] - sentB[(0, i)]) / 1e6 for i in range(n))
        row = [tag, nB, lone, ls, lb, round(rtt1, 3), round(rtt2, 3), round(rs, 3), round(rb, 3),
               ldB[0], round(ldB[1], 6), ld1[0] + ld2[0], round(ld1[1] + ld2[1], 6),
               n, u_lone, u_lboth, round(lat0, 3), round(lat1, 3), round(first, 3), round(gap, 3)]
        print(",".join(map(str, row))); out.write(",".join(map(str, row)) + "\n"); out.flush()
