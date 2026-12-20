#!/bin/bash
# memmon.sh <outfile>: every 120 s, for each live percall_bench.py process: label, RSS, AnonHugePages (THP),
# NUMA node split of its pages (numa_maps), node MemFree. Exits when the campaign driver is gone and no harness runs.
out=$1
while :; do
  ts=$(date +%FT%T)
  n0f=$(awk '/MemFree/{print int($4/1048576)}' /sys/devices/system/node/node0/meminfo)
  n1f=$(awk '/MemFree/{print int($4/1048576)}' /sys/devices/system/node/node1/meminfo)
  mhz=$(awk -F: '/^processor/{p=$2+0} /cpu MHz/{m[p]=$2+0} END{a=0;b=0;for(c=0;c<128;c++)a+=m[c];for(c=192;c<320;c++)b+=m[c];printf "mhz0-127=%d mhz192-319=%d", a/128, b/128}' /proc/cpuinfo)
  pids=$(pgrep -f "python3 .*percall_bench.py --label")
  for p in $pids; do
    lab=$(tr '\0' ' ' < /proc/$p/cmdline | sed 's/.*--label \([^ ]*\).*/\1/')
    rss=$(awk '/^Rss/{print int($2/1048576)}' /proc/$p/smaps_rollup 2>/dev/null)
    thp=$(awk '/^AnonHugePages/{print int($2/1048576)}' /proc/$p/smaps_rollup 2>/dev/null)
    nm=$(awk '{for(i=1;i<=NF;i++) if($i ~ /^N[0-9]=/){split($i,a,"=");s[a[1]]+=a[2]}} END{printf "N0=%d N1=%d", s["N0"]*4/1048576, s["N1"]*4/1048576}' /proc/$p/numa_maps 2>/dev/null)
    echo "$ts $lab pid=$p rssGB=$rss thpGB=$thp $nm node0free=$n0f node1free=$n1f load=$(cut -d' ' -f1 /proc/loadavg) $mhz"
  done >> $out
  if ! pgrep -f "campaign.sh|seqrun.sh" >/dev/null && [ -z "$pids" ]; then exit 0; fi
  sleep 120
done
