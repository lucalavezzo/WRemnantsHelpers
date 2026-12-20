#!/bin/bash
# campaign.sh "<V1>:<mode1> <V2>:<mode2>" ["..." ...]
# Runs pairs of variants CONCURRENTLY (V1 on 0-127, V2 on 192-319; TAG=conc), one pair after the other: waits for
# both processes of a pair to exit before launching the next. A pair entry with one variant runs it alone on 0-127.
# Waits first for any live harness (registry /tmp/ad-stack-bench-cores) to exit. Log: logs/campaign.log.
S=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261217-percall-timings/scripts
REG=/tmp/ad-stack-bench-cores
live() { local n=0 f p; for f in $REG/*.json; do [ -e "$f" ] || continue; p=$(basename $f .json); kill -0 $p 2>/dev/null && n=$((n+1)); done; echo $n; }
echo "[campaign] $(date -Is) start: $*"
while [ "$(live)" -gt 0 ]; do sleep 60; done
for pair in "$@"; do
  set -- $pair
  cores=(0-127 192-319); pids=()
  avail=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)
  while [ "$avail" -lt 600 ]; do echo "[campaign] $(date -Is) MemAvailable ${avail} GB < 600, waiting"; sleep 120; avail=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo); done
  i=0
  for vm in "$@"; do
    v=${vm%%:*}; m=${vm##*:}
    out=$(TAG=${TAG:-conc} $S/launch.sh $v ${cores[$i]} $m 2>&1)
    echo "[campaign] $(date -Is) $v $m on ${cores[$i]}: $out"
    pid=$(echo "$out" | awk '/^pid /{print $2}')
    [ -n "$pid" ] && pids+=($pid)
    i=$((i+1)); sleep 20
  done
  for p in "${pids[@]}"; do while kill -0 $p 2>/dev/null; do sleep 60; done; done
  echo "[campaign] $(date -Is) pair done: $pair  load $(cut -d' ' -f1-3 /proc/loadavg)"
done
echo "[campaign] $(date -Is) all done"
