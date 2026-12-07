#!/usr/bin/env bash
# Run as root on PC2. Only the current Cloud container's veth pair is touched.
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "Use sudo bash $0 ..." >&2; exit 1; }
action="${1:-status}"
case "$action" in
  status|clear|rate128|rate32|delay150) ;;
  *) echo "Usage: $0 status|clear|rate128|rate32|delay150" >&2; exit 2 ;;
esac
pid=$(docker inspect -f '{{.State.Pid}}' wf-iot-cloud)
[[ "$pid" =~ ^[0-9]+$ && "$pid" -gt 1 ]] || { echo "Cloud not running" >&2; exit 1; }
inside=$(nsenter -t "$pid" -n ip -o link show dev eth0)
[[ "$inside" =~ ^([0-9]+):[[:space:]]eth0@if([0-9]+): ]] || { echo "Unexpected container interface: $inside" >&2; exit 1; }
idx="${BASH_REMATCH[1]}"
peeridx="${BASH_REMATCH[2]}"
peerline=$(ip -o link show | awk -v n="$peeridx:" '$1==n')
[[ "$peerline" =~ ^[0-9]+:[[:space:]](veth[[:alnum:]_]+)@if([0-9]+): ]] || { echo "Unexpected host peer: $peerline" >&2; exit 1; }
peer="${BASH_REMATCH[1]}"
[[ "${BASH_REMATCH[2]}" == "$idx" && -e "/sys/class/net/$peer/ifindex" ]] || { echo "Peer mismatch" >&2; exit 1; }
[[ "$(cat "/sys/class/net/$peer/ifindex")" == "$peeridx" ]] || exit 1
qhost() { tc "$@" dev "$peer"; }
qcloud() { nsenter -t "$pid" -n tc "$@" dev eth0; }
# Read the root only; never replace an existing foreign qdisc.
hostroot() { qhost qdisc show | awk '$0 ~ / root / {print $2, $3}'; }
cloudroot() { qcloud qdisc show | awk '$0 ~ / root / {print $2, $3}'; }
report() {
  date -u +%FT%T.%3NZ
  echo "pid=$pid host_peer=$peer host_index=$peeridx cloud_index=$idx"
  echo "HOST -> CLOUD"; tc -s qdisc show dev "$peer"
  echo "CLOUD -> HOST"; nsenter -t "$pid" -n tc -s qdisc show dev eth0
}
if [[ "$action" == status ]]; then report; exit; fi
if [[ "$action" == clear ]]; then
  report
  # Only remove the handle reserved by this script.
  h=$(hostroot); c=$(cloudroot)
  [[ "$h" == "noqueue 0:" || "$h" == "netem 7a1:" ]] || { echo "Foreign host qdisc: $h" >&2; exit 1; }
  [[ "$c" == "noqueue 0:" || "$c" == "netem 7a1:" ]] || { echo "Foreign cloud qdisc: $c" >&2; exit 1; }
  if [[ "$h" == "netem 7a1:" ]]; then tc qdisc del dev "$peer" root handle 7a1:; fi
  if [[ "$c" == "netem 7a1:" ]]; then nsenter -t "$pid" -n tc qdisc del dev eth0 root handle 7a1:; fi
  echo "After clear"; report; exit
fi
[[ "$(hostroot)" == "noqueue 0:" && "$(cloudroot)" == "noqueue 0:" ]] || { echo "Clear existing experiment first; foreign qdiscs are not overwritten" >&2; exit 1; }
case "$action" in
  rate128) opts=(rate 128kbit);;
  rate32) opts=(rate 32kbit);;
  delay150) opts=(delay 150ms);;
esac
echo "Applying $action (per direction), limit 1000 packets"
tc qdisc add dev "$peer" root handle 7a1: netem limit 1000 "${opts[@]}"
if ! nsenter -t "$pid" -n tc qdisc add dev eth0 root handle 7a1: netem limit 1000 "${opts[@]}"; then
  tc qdisc del dev "$peer" root handle 7a1:
  echo "Failed to configure Cloud egress; host change rolled back" >&2
  exit 1
fi
report
