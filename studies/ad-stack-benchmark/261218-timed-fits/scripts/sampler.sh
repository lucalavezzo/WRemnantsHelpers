#!/bin/bash
# sampler.sh <outfile> : every 10 s, for the rabbit_fit.py process of this user pinned to 0-127, log
#   epoch utime+stime(s, all threads) VmRSS_GB VmHWM_GB nthreads node0_free_GB loadavg1
# (cross-check of perf's task-clock and the RSS-vs-phase curve). Exits when its parent queue file says so.
out=$1; tck=$(getconf CLK_TCK)
while [ -e "$out.run" ]; do
  p=""
  for q in $(pgrep -u "$USER" -f "rabbit_fit\.py .*261218_timed_fits"); do
    case "$(cat /proc/$q/comm 2>/dev/null)" in python*|rabbit_fit*) p=$q; break;; esac
  done
  if [ -n "$p" ] && [ -r /proc/$p/stat ]; then
    read -r ut st <<<"$(awk '{print $14, $15}' /proc/$p/stat 2>/dev/null)"
    rss=$(awk '/^VmRSS/{printf "%.2f",$2/1048576}' /proc/$p/status 2>/dev/null)
    hwm=$(awk '/^VmHWM/{printf "%.2f",$2/1048576}' /proc/$p/status 2>/dev/null)
    thr=$(awk '/^Threads/{print $2}' /proc/$p/status 2>/dev/null)
    n0=$(awk '/MemFree/{printf "%.0f",$4/1048576}' /sys/devices/system/node/node0/meminfo)
    echo "$(date +%s.%N | cut -c1-14) $p $(( (ut+st)/tck )) $rss $hwm $thr $n0 $(cut -d' ' -f1 /proc/loadavg)" >> "$out"
  fi
  sleep 10
done
