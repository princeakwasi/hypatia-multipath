# True multipath experiments (seminar 6008S, Topic 5)

Both copies of each status message travel in ONE ns-3 simulation, each on its own link-disjoint path.

How it works (no change to Hypatia's routing code):
1. `paper/satellite_networks_state/gen_mp.py A` builds the 25x25 network with two extra ground stations:
   node 725 = copy of Manila, node 726 = copy of Dalian (same coordinates).
2. `gen_mp.py P2 140-139,139-138,138-164,164-163` builds the same network without the four ISLs of path 1.
3. `merge.py` combines the forwarding state: destinations 725/726 use the path-2 network, all others the full
   network. Interface ids of the path-2 entries are remapped to the full ISL list.
   Result: 644->708 uses path 1 (140,139,138,164,163); 644/725->726 uses path 2 (381,382,383,384,358).
   This works like a dual-homed receiver (two addresses), the same idea MPTCP uses.
4. Planned ISL outages: env var `OUTAGES="a-b:start_ns:end_ns;c-d:start_ns:end_ns"` (patch in
   topology-satellite-network.cc), so both paths can fail in the same run.
5. `run_exp.py` runs each condition three times (both copies in one simulation, path 1 alone, path 2 alone)
   with pingmesh, plus a one-way UDP run where both copies leave the same sender (shared uplink).

`results.csv` columns: tag, #outages, lost one path, lost two paths (separate runs combined), lost two paths
(one simulation), RTT path1, RTT path2, first-answer RTT (separate), first-answer RTT (one sim), loaded ISL
directions (one sim), utilization sum (one sim), loaded ISL directions (separate), utilization sum (separate),
UDP packets, UDP lost path 1, UDP lost both, UDP one-way path1 ms, UDP one-way path2 ms, UDP first arrival ms,
send gap between copies ms.

## Load test (`load.py`, `load_results.tsv`)
Background UDP traffic from the same sender (644 -> 643) shares only the sender's ground uplink (10 Mbit/s).
Columns: background rate, lost/mean one-way delay with one path, two paths estimated from separate runs
(lost, mean, max), two paths in one simulation (lost, mean, max).

## Real Linux check (`linux_namespaces/`)
The two paths rebuilt as Linux network namespaces (no satellite delay: this sandbox has no netem).
`lab.py`: real UDP copies over both paths with planned outages. `mptcp_lab.py`: one TCP stream vs one MPTCP
connection with a second subflow over path 2, 1 s and 2 s outage on path 1.
