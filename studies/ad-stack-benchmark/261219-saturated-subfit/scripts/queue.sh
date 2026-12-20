#!/bin/bash
# queue.sh [runs...] (default S1 S0): ONE AT A TIME on cores 0-127 (HARD RULE), after 261219-recipe-retime's queue.
# Launch detached: setsid nohup bash queue.sh > ../logs/queue.out 2>&1 < /dev/null &
# Stop between runs: touch ../logs/STOP
T=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261219-saturated-subfit
RT=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261219-recipe-retime
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261219_saturated_subfit
IMG=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69
ST=$T/logs/status.txt
RUNS=("$@"); [ ${#RUNS[@]} -eq 0 ] && RUNS=(S1 S0)
declare -A NEED=([S1]=100 [S0]=230)
say() { echo "$(date '+%F %T') $*" >> $ST; }
node0_avail_gb() { awk '/MemFree|Inactive\(file\)/{s+=$4} END{printf "%d", s/1048576}' /sys/devices/system/node/node0/meminfo; }
our_rabbit() { pgrep -u "$USER" -f "rabbit_fit\.py" | while read -r q; do case "$(cat /proc/$q/comm 2>/dev/null)" in python*) echo "$q:$(grep Cpus_allowed_list /proc/$q/status | cut -f2)";; esac; done | tr '\n' ' '; }
retime_done() { grep -qE "no pending runs, slot ends|STOP present, slot ends" $RT/logs/status.txt; }
say "queue start pid $$ runs ${RUNS[*]}"
until retime_done; do sleep 300; done
say "recipe-retime queue reports ended: $(tail -1 $RT/logs/status.txt)"
for RUN in "${RUNS[@]}"; do
  [ -e $T/logs/STOP ] && { say "STOP present: queue ends before $RUN"; break; }
  while :; do
    a=$(node0_avail_gb); r=$(our_rabbit); t=$(ps -L -u $USER --no-headers | wc -l)
    [ "$a" -ge "${NEED[$RUN]}" ] && [ -z "$r" ] && [ "$t" -lt 20000 ] && break
    say "$RUN waiting (node0 free+inactive ${a} GB need ${NEED[$RUN]}; our rabbit_fit procs '${r}'; user threads $t)"
    sleep 300
  done
  OUT=$CE/$RUN; mkdir -p $OUT
  log=$OUT/fit_${RUN}_$(date +%y%m%d_%H%M%S).log
  ln -sfn $log $T/logs/fit_${RUN}.log
  say "$RUN START log $log (node0 free+inactive $(node0_avail_gb) GB, loadavg $(cut -d' ' -f1-3 /proc/loadavg))"
  cat /proc/stat > $OUT/stat_pre0; sleep 10; cat /proc/stat > $OUT/stat_pre1
  say "$RUN pre-start busy (10 s): $(python3 $T/scripts/cpubusy.py $OUT/stat_pre0 $OUT/stat_pre1)"
  cat /proc/stat > $OUT/stat_start; rm -f $OUT/.done
  ( while [ ! -e $OUT/.done ]; do
      p=$(pgrep -u $USER -f "rabbit_fit\.py .*261219_saturated_subfit/$RUN " | while read q; do case "$(cat /proc/$q/comm)" in python*) echo $q;; esac; done | head -1)
      [ -n "$p" ] && echo "$(date +%s) $p $(awk '{print ($14+$15)/100}' /proc/$p/stat) $(awk '/^VmRSS/{printf "%.2f",$2/1048576}' /proc/$p/status) $(awk '/^VmHWM/{printf "%.2f",$2/1048576}' /proc/$p/status) $(cut -d' ' -f1 /proc/loadavg)" >> $OUT/sampler.txt
      sleep 10; done ) &
  taskset -c 0-127 singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs/ $IMG \
    bash $T/scripts/fit_incontainer.sh $RUN $OUT 2>&1 \
    | python3 -u /home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261218-timed-fits/scripts/ts.py > $log
  touch $OUT/.done; cat /proc/stat > $OUT/stat_end
  say "$RUN run-average busy: $(python3 $T/scripts/cpubusy.py $OUT/stat_start $OUT/stat_end)"
  say "$RUN END time_v $(grep -o "Exit status: .*" $OUT/time_v.txt) (loadavg $(cut -d' ' -f1-3 /proc/loadavg))"
done
say "queue done"
