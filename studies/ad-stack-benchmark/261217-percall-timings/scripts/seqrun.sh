#!/bin/bash
# seqrun.sh <cores> "V:mode" ... : run the entries ONE AT A TIME on <cores> (each waits for the previous to exit).
# Label tag from $TAG (default seq). Used for the sequential timing campaign on 0-127 (node 0) and for the
# count-only runs on 192-319.
S=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261217-percall-timings/scripts
cores=$1; shift
echo "[seqrun] $(date -Is) start on $cores: $*"
for vm in "$@"; do
  v=${vm%%:*}; m=${vm##*:}
  out=$(TAG=${TAG:-seq} $S/launch.sh $v $cores $m 2>&1)
  echo "[seqrun] $(date -Is) $v $m on $cores: $out"
  pid=$(echo "$out" | awk '/^pid /{print $2}')
  [ -n "$pid" ] || { echo "[seqrun] launch failed, stopping"; exit 1; }
  while kill -0 $pid 2>/dev/null; do sleep 30; done
  echo "[seqrun] $(date -Is) done $v $m  load $(cut -d' ' -f1-3 /proc/loadavg)"
done
echo "[seqrun] $(date -Is) all done"
