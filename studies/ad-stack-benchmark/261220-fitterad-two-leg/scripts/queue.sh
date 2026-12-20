#!/bin/bash
# queue.sh: DEF then GN, one at a time, pinned to cores 0-127 (HARD RULE of the study), with pre-start and run-average
# core-busy records and a 30 s RSS sampler. Status lines -> logs/status.txt.
T=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261220-fitterad-two-leg
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261220_fitterad_two_leg
IMG=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69
TS=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261218-timed-fits/scripts/ts.py
ST=$T/logs/status.txt
say() { echo "$(date '+%F %T') $*" >> $ST; }
say "queue start pid $$"
for RUN in ${@:-DEF GN}; do
  [ -e $T/logs/STOP ] && { say "STOP present"; break; }
  OUT=$CE/$RUN; mkdir -p $OUT
  log=$OUT/run_${RUN}_$(date +%y%m%d_%H%M%S).log
  ln -sfn $log $T/logs/run_${RUN}.log
  others=$(pgrep -u $USER -f "rabbit_fit\.py" | while read q; do echo "$q:$(grep Cpus_allowed_list /proc/$q/status | cut -f2)"; done | tr '\n' ' ')
  say "$RUN our rabbit procs before start: [${others}]"
  cat /proc/stat > $OUT/stat_pre0; sleep 10; cat /proc/stat > $OUT/stat_pre1
  n0=$(awk '/MemFree/{printf "%d",$4/1048576}' /sys/devices/system/node/node0/meminfo)
  say "$RUN START log $log; pre-start busy (10 s): $(python3 $T/scripts/cpubusy.py $OUT/stat_pre0 $OUT/stat_pre1); MemFree node0 ${n0} GB; loadavg $(cut -d' ' -f1-3 /proc/loadavg)"
  cat /proc/stat > $OUT/stat_start; rm -f $OUT/.done
  ( while [ ! -e $OUT/.done ]; do
      for p in $(pgrep -u $USER -f "rabbit_fit\.py .*261220_fitterad_two_leg/$RUN "); do case "$(cat /proc/$p/comm 2>/dev/null)" in python*)
        echo "$(date +%s) $p $(awk '{print ($14+$15)/100}' /proc/$p/stat) $(awk '/^VmRSS/{printf "%.2f",$2/1048576}' /proc/$p/status) $(cut -d' ' -f1 /proc/loadavg)" >> $OUT/sampler.txt;; esac; done
      sleep 30; done ) &
  taskset -c 0-127 singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs/ $IMG \
    bash $T/scripts/run_incontainer.sh $RUN $OUT 2>&1 | python3 -u $TS > $log
  rc=${PIPESTATUS[0]}; touch $OUT/.done
  cat /proc/stat > $OUT/stat_end
  say "$RUN run-average busy: $(python3 $T/scripts/cpubusy.py $OUT/stat_start $OUT/stat_end)"
  say "$RUN END rc=$rc time_v $(grep -o 'Exit status: .*' $OUT/time_v.txt) (loadavg $(cut -d' ' -f1-3 /proc/loadavg))"
done
say "queue end"
