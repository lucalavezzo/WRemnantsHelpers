#!/bin/bash
# launch.sh <run>  (setsid, on the host)
# Waits for a free disjoint 128-physical-core set, then runs <run> pinned there exactly as
# 261219-gn-convergence/scripts/slot.sh does (taskset, THP off, numactl, perf stat, time -v, 30 s RSS/CPU sampler).
# The three sets are gn-convergence's slots; a set is free when that task's slot worker for it has exited (its queue
# is done), no running rabbit_fit has an affinity overlapping it, and the other run of this task has not claimed it.
RUN=$1
T=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261219-c2-walls
GN=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261219-gn-convergence
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261219_c2_walls
IMG=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69
ST=$T/logs/status.txt
declare -A CORES=([S0]="0-127" [S1]="192-319" [S2]="128-191,320-383")
declare -A MEMA=([S0]="--membind=0" [S1]="--membind=1" [S2]="--interleave=0,1")
declare -A GNPID=([S0]=3125273 [S1]=3124796 [S2]=3125034)
say() { echo "$(date '+%F %T') [$RUN] $*" >> $ST; }
expand() { python3 -c "import sys
s=set()
for p in sys.argv[1].split(','):
    a,_,b=p.partition('-'); s.update(range(int(a),int(b or a)+1))
print(' '.join(map(str,sorted(s))))" "$1"; }
overlap_busy() {  # any running rabbit_fit (any user) whose affinity overlaps cores $1 (physical + HT siblings)
  local want=" $(expand "$1") "
  for p in $(pgrep -f rabbit_fit.py); do
    case "$(cat /proc/$p/comm 2>/dev/null)" in python*) ;; *) continue;; esac
    for c in $(expand "$(awk '/Cpus_allowed_list/{print $2}' /proc/$p/status 2>/dev/null)"); do
      c=$(( c % 384 )); [[ "$want" == *" $c "* ]] && return 0
    done
  done
  return 1
}
say "launcher pid $$ waiting for a free core set"
SLOT=""
while [ -z "$SLOT" ]; do
  [ -e $T/logs/STOP ] && { say "STOP present, not launching"; exit 0; }
  for s in S1 S2 S0; do
    kill -0 ${GNPID[$s]} 2>/dev/null && continue          # gn-convergence slot still alive (running or will run)
    overlap_busy "${CORES[$s]}" && continue
    exec 9>$T/logs/claim_$s.lock
    if flock -n 9 && [ ! -s $T/logs/claim_$s ]; then echo $RUN > $T/logs/claim_$s; SLOT=$s; break; fi
    exec 9>&-
  done
  [ -z "$SLOT" ] && sleep 120
done
C=${CORES[$SLOT]} MEM=${MEMA[$SLOT]}
OUT=$CE/$RUN; mkdir -p $OUT
log=$OUT/fit_${RUN}_$(date +%y%m%d_%H%M%S).log
ln -sfn $log $T/logs/fit_${RUN}.log
n0=$(awk '/MemFree/{printf "%d",$4/1048576}' /sys/devices/system/node/node0/meminfo)
n1=$(awk '/MemFree/{printf "%d",$4/1048576}' /sys/devices/system/node/node1/meminfo)
say "START on $SLOT cores $C mem '$MEM' log $log (MemFree node0 ${n0} GB node1 ${n1} GB, loadavg $(cut -d' ' -f1-3 /proc/loadavg))"
rm -f $OUT/.done
( while [ ! -e $OUT/.done ]; do
    p=$(pgrep -u $USER -f "rabbit_fit\.py .*261219_c2_walls/$RUN " | while read q; do case "$(cat /proc/$q/comm)" in python*) echo $q;; esac; done | head -1)
    [ -n "$p" ] && echo "$(date +%s) $p $(awk '{print ($14+$15)/100}' /proc/$p/stat) $(awk '/^VmRSS/{printf "%.2f",$2/1048576}' /proc/$p/status) $(awk '/^VmHWM/{printf "%.2f",$2/1048576}' /proc/$p/status) $(cut -d' ' -f1 /proc/loadavg)" >> $OUT/sampler.txt
    sleep 30; done ) &
taskset -c $C singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs/ $IMG \
  bash $T/scripts/fit_incontainer.sh $RUN $OUT "$MEM" 2>&1 | python3 -u /home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261218-timed-fits/scripts/ts.py > $log
touch $OUT/.done
say "END on $SLOT: rabbit $(grep -o 'Exit status: .*' $OUT/time_v.txt) (loadavg $(cut -d' ' -f1-3 /proc/loadavg))"
: > $T/logs/claim_$SLOT
