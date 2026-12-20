#!/bin/bash
# queue.sh [labels...] : the L8 timed fits, ONE AT A TIME, in the order given (default G1 G2 G3 E1 E0).
# Launch detached:  setsid nohup bash queue.sh > ../logs/queue.log 2>&1 < /dev/null &
# Each fit: gate (node-0 memory, nothing else of ours heavy, user threads) -> sampler -> pinned fit (cores 0-127,
# THP off, membind 0, perf stat, /usr/bin/time) -> log with epoch timestamps per line.
# Skips a label whose fitresults_<label>.hdf5 already exists. Stop the queue: touch ../logs/STOP (checked between fits).
TASK=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261218-timed-fits
S=$TASK/scripts
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261218_timed_fits
IMG=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69
CORES=0-127
source $S/variants.sh
ORDER=("$@"); [ ${#ORDER[@]} -eq 0 ] && ORDER=(G1 G2 G3 E1 E0)
ST=$TASK/logs/queue_status.txt
say() { echo "$(date '+%F %T') $*" | tee -a $ST; }

node0_avail_gb() { awk '/MemFree|Inactive\(file\)/{s+=$4} END{printf "%d", s/1048576}' /sys/devices/system/node/node0/meminfo; }
our_heavy() {   # our heavy compute processes (other than this queue's own fit) -- none may run while we time
  pgrep -u "$USER" -f "rabbit_fit\.py|percall_bench\.py|prepare_cache\.py|cache_to_theorycorr|mz_dilepton\.py|setupRabbit\.py" \
    | while read -r q; do case "$(cat /proc/$q/comm 2>/dev/null)" in bash|sh|pgrep|singularity|time|perf|numactl) ;; *) echo $q;; esac; done
}
user_threads() { ps -L -u "$USER" --no-headers 2>/dev/null | wc -l; }

say "queue start: order ${ORDER[*]} pid $$ host $(hostname)"
for V in "${ORDER[@]}"; do
  [ -e $TASK/logs/STOP ] && { say "STOP file present: queue ends before $V"; break; }
  OUT=$CE/$V
  if [ -s $OUT/fitresults_$V.hdf5 ]; then say "$V: result exists, skipped"; continue; fi
  need=${VMEM[$V]}
  while :; do
    a=$(node0_avail_gb); h=$(our_heavy | tr '\n' ' '); t=$(user_threads)
    if [ "$a" -ge "$need" ] && [ -z "$h" ] && [ "$t" -lt 20000 ]; then break; fi
    say "$V: waiting (node0 free+inactive-file ${a} GB, need ${need}; our heavy pids: '${h}'; user threads $t)"
    sleep 300
  done
  mkdir -p $OUT
  ts=$(date +%y%m%d_%H%M%S)
  log=$OUT/fit_${V}_${ts}.log
  ln -sfn $log $TASK/logs/fit_${V}.log
  touch $OUT/sampler.txt.run
  bash $S/sampler.sh $OUT/sampler.txt & spid=$!
  say "$V: START log $log (node0 avail $(node0_avail_gb) GB, loadavg $(cut -d' ' -f1-3 /proc/loadavg), user threads $(user_threads))"
  taskset -c $CORES singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs/ $IMG \
    bash $S/fit_incontainer.sh $V ${VSL[$V]} ${VOVL[$V]} ${VWREM[$V]} ${VGN[$V]} $OUT 2>&1 | python3 -u $S/ts.py > $log
  rc=${PIPESTATUS[0]}
  rm -f $OUT/sampler.txt.run; wait $spid 2>/dev/null
  say "$V: END rc=$rc result $( [ -s $OUT/fitresults_$V.hdf5 ] && echo present || echo MISSING ) (loadavg $(cut -d' ' -f1-3 /proc/loadavg))"
done
say "queue done"
