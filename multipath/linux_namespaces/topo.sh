#!/bin/bash
# Two disjoint paths A -> B as Linux network namespaces (real kernel stack).
# Path 1: A-140-139-138-164-163-B  (10.1.x.0/24)   Path 2: A-381-382-383-384-358-B  (10.2.x.0/24)
set -e
P1=(A s140 s139 s138 s164 s163 B); P2=(A s381 s382 s383 s384 s358 B)
for n in A B s140 s139 s138 s164 s163 s381 s382 s383 s384 s358; do ip netns del $n 2>/dev/null || true; ip netns add $n; ip -n $n link set lo up; done
mk() { # path idx nodes...
  local p=$1; shift; local nodes=("$@")
  for ((i=0;i<${#nodes[@]}-1;i++)); do
    a=${nodes[$i]}; b=${nodes[$((i+1))]}
    ia="p${p}h${i}a"; ib="p${p}h${i}b"
    ip link add $ia netns $a type veth peer name $ib netns $b
    ip -n $a addr add 10.$p.$i.1/24 dev $ia; ip -n $b addr add 10.$p.$i.2/24 dev $ib
    ip -n $a link set $ia up; ip -n $b link set $ib up
  done
  local last=$((${#nodes[@]}-2))
  # forward routes: everything on path p toward B's address 10.p.last.2 ; back toward A's 10.p.0.1
  for ((i=1;i<${#nodes[@]}-1;i++)); do
    n=${nodes[$i]}; ip netns exec $n sysctl -qw net.ipv4.ip_forward=1
    ip -n $n route add 10.$p.$last.0/24 via 10.$p.$i.2 2>/dev/null || true
    ip -n $n route add 10.$p.0.0/24 via 10.$p.$((i-1)).1 2>/dev/null || true
  done
}
mk 1 "${P1[@]}"; mk 2 "${P2[@]}"
L1=$((${#P1[@]}-2)); L2=$((${#P2[@]}-2))
# A reaches B's path-p address via path p; B answers A's path-p address via path p
ip -n A route add 10.1.$L1.0/24 via 10.1.0.2; ip -n A route add 10.2.$L2.0/24 via 10.2.0.2
ip -n B route add 10.1.0.0/24 via 10.1.$L1.1; ip -n B route add 10.2.0.0/24 via 10.2.$L2.1
echo "A: 10.1.0.1 / 10.2.0.1   B: 10.1.$L1.2 / 10.2.$L2.2"
