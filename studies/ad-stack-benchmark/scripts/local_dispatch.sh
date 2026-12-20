#!/bin/bash
# v2 (2026-12-15, after the v1 incident): build the cache's missing jobs LOCALLY from a job list.
#   local_dispatch.sh <joblist: lines "name lo hi"> <max_concurrent> <threads_per_job> [user_thread_budget]
# Success = the shard file exists afterwards (never the exit code). Never touches condor.
# Does not start a job while this user's total thread count is above the budget (default 24000 of the 32768 ceiling).
LIST=$1; K=${2:-24}; NT=${3:-8}; TBUDGET=${4:-24000}
RUN=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches/hq_btqt_s24_261215
BUILD=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261215-cache-build/scripts/local_build.sh
LOGD=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261215-cache-build/logs/local_dispatch
STOP=$LOGD/STOP
declare -A PIDS
mapfile -t JOBS < "$LIST"; i=0
echo "$(date -Is) dispatcher v2 start list=$LIST n=${#JOBS[@]} K=$K NT=$NT budget=$TBUDGET pid=$$" >> $LOGD/dispatch.log
while true; do
  for n in "${!PIDS[@]}"; do
    if ! kill -0 ${PIDS[$n]} 2>/dev/null; then
      if [ -f $RUN/shards/$n.npz ]; then echo "$(date -Is) OK $n" >> $LOGD/dispatch.log; else echo "$(date -Is) FAILED $n (no shard; see $LOGD/$n.log)" >> $LOGD/dispatch.log; fi
      unset PIDS[$n]
    fi
  done
  if [ -e $STOP ] || [ $i -ge ${#JOBS[@]} ]; then
    [ ${#PIDS[@]} -eq 0 ] && { echo "$(date -Is) dispatcher v2 exit (stop=$([ -e $STOP ] && echo yes || echo no), next=$i/${#JOBS[@]})" >> $LOGD/dispatch.log; exit 0; }
    sleep 60; continue
  fi
  nthr=$(ps -u lavezzo -L --no-headers | wc -l)
  if [ ${#PIDS[@]} -lt $K ] && [ $nthr -lt $TBUDGET ]; then
    read -r name lo hi <<<"${JOBS[$i]}"; i=$((i+1))
    if [ -f $RUN/shards/$name.npz ]; then echo "$(date -Is) skip $name (shard exists)" >> $LOGD/dispatch.log; continue; fi
    bash $BUILD $name $lo $hi $NT $RUN v2 > $LOGD/$name.log 2>&1 &
    PIDS[$name]=$!
    echo "$(date -Is) start $name bins $lo:$hi pid ${PIDS[$name]} (user threads $nthr)" >> $LOGD/dispatch.log
    sleep 20; continue
  fi
  sleep 60
done
