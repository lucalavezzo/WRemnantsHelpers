#!/bin/bash
# slot.sh <slotname> <cores> <numactl mem arg> [wait_e0] [pending-list name]
# One worker per disjoint 128-physical-core set. Pops the next run label from logs/pending.txt (flock) and runs it
# pinned (taskset <cores>, THP off, numactl <mem>, perf stat, time -v), until the list is empty or logs/STOP exists.
# wait_e0: first wait until 261218-timed-fits' queue logs "E0: END" (cores 0-127 busy until then).
SLOT=$1 CORES=$2 MEM=$3 WAITE0=${4:-0} PEND=${5:-pending}
T=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261219-recipe-retime
TFQ=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261218-timed-fits/logs/queue_status.txt
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261219_recipe_retime
IMG=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69
ST=$T/logs/status.txt
say() { echo "$(date '+%F %T') [$SLOT $CORES] $*" >> $ST; }
say "slot start pid $$"
if [ "$WAITE0" = 1 ]; then
  until grep -q "E0: END" $TFQ; do sleep 120; done
  sleep 60; say "E0 ended; slot opens"
fi
while :; do
  [ -e $T/logs/STOP ] && { say "STOP present, slot ends"; break; }
  RUN=$(flock $T/logs/$PEND.lock bash -c "f=$T/logs/$PEND.txt; r=\$(head -1 \$f); [ -n \"\$r\" ] && sed -i 1d \$f; echo \$r")
  [ -z "$RUN" ] && { say "no pending runs, slot ends"; break; }
  while [ $(ps -L -u $USER --no-headers | wc -l) -gt 20000 ]; do say "$RUN waiting: user threads"; sleep 300; done
  OUT=$CE/$RUN; mkdir -p $OUT
  case $RUN in *x) src=${RUN%x}; [ "$src" != "${src%X40}" ] && src=X40c || src=${src}g
     if [ ! -s $CE/$src/snapshot_fitresults_$src.hdf5 ]; then say "$RUN SKIPPED: no endpoint snapshot from $src"; continue; fi;; esac
  log=$OUT/fit_${RUN}_$(date +%y%m%d_%H%M%S).log
  ln -sfn $log $T/logs/fit_${RUN}.log
  n0=$(awk '/MemFree/{printf "%d",$4/1048576}' /sys/devices/system/node/node0/meminfo)
  n1=$(awk '/MemFree/{printf "%d",$4/1048576}' /sys/devices/system/node/node1/meminfo)
  say "$RUN START log $log (MemFree node0 ${n0} GB node1 ${n1} GB, loadavg $(cut -d' ' -f1-3 /proc/loadavg))"
  rm -f $OUT/.done
  # HARD RULE checks: nothing else of ours on 0-127; busyness of cores/siblings over 10 s before start
  others=$(pgrep -u $USER -f "rabbit_fit\.py|scetlib" | while read q; do echo "$q:$(grep Cpus_allowed_list /proc/$q/status | cut -f2)"; done | tr '\n' ' ')
  say "$RUN our rabbit/scetlib procs before start: [${others}]"
  cat /proc/stat > $OUT/stat_pre0; sleep 10; cat /proc/stat > $OUT/stat_pre1
  say "$RUN pre-start busy (10 s): $(python3 $T/scripts/cpubusy.py $OUT/stat_pre0 $OUT/stat_pre1)"
  cat /proc/stat > $OUT/stat_start
  ( while [ ! -e $OUT/.done ]; do
      p=$(pgrep -u $USER -f "rabbit_fit\.py .*261219_recipe_retime/$RUN " | while read q; do case "$(cat /proc/$q/comm)" in python*) echo $q;; esac; done | head -1)
      [ -n "$p" ] && echo "$(date +%s) $p $(awk '{print ($14+$15)/100}' /proc/$p/stat) $(awk '/^VmRSS/{printf "%.2f",$2/1048576}' /proc/$p/status) $(awk '/^VmHWM/{printf "%.2f",$2/1048576}' /proc/$p/status) $(cut -d' ' -f1 /proc/loadavg)" >> $OUT/sampler.txt
      sleep 30; done ) &
  taskset -c $CORES singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs/ $IMG \
    bash $T/scripts/fit_incontainer.sh $RUN $OUT "$MEM" 2>&1 | python3 -u /home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261218-timed-fits/scripts/ts.py > $log
  rc=${PIPESTATUS[0]}; touch $OUT/.done
  cat /proc/stat > $OUT/stat_end
  say "$RUN run-average busy: $(python3 $T/scripts/cpubusy.py $OUT/stat_start $OUT/stat_end)"
  say "$RUN END time_v $(grep -o "Exit status: .*" $OUT/time_v.txt) (loadavg $(cut -d" " -f1-3 /proc/loadavg))"
done
