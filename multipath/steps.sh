#!/bin/bash
# Usage: bash multipath/steps.sh <build|gen|merge|check|exp|load|linux|mptcp>   (run from the repo root)
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd); MP=$ROOT/multipath; G=$ROOT/paper/satellite_networks_state/gen_data
A=$G/mpA_algorithm_free_one_only_over_isls; P2=$G/mpP2_algorithm_free_one_only_over_isls; M=$MP/gen/mp_merged
PY=${WAF_PYTHON:-python3}
case "$1" in
  build) cd $ROOT/ns3-sat-sim/simulator && $PY ./waf build ;;
  gen)   cd $ROOT/paper/satellite_networks_state
         python3 gen_mp.py A
         python3 gen_mp.py P2 140-139,139-138,138-164,164-163 ;;
  merge) python3 $MP/merge.py $A $P2 $M 725,726 ;;
  check) for p in "644 708" "725 726" "726 725" "644 726"; do python3 $MP/trace_path.py $M $p; done ;;
  exp)   rm -f $MP/results.csv; cd $MP && python3 run_exp.py && column -s, -t < $MP/results.csv ;;
  load)  cd $MP && python3 load.py ;;
  linux) cd $MP/linux_namespaces && sudo bash topo.sh && sudo python3 lab.py ;;
  mptcp) cd $MP/linux_namespaces && sudo bash topo.sh && sudo python3 mptcp_lab.py ;;
  *) echo "Usage: bash multipath/steps.sh <build|gen|merge|check|exp|load|linux|mptcp>"; exit 1 ;;
esac
