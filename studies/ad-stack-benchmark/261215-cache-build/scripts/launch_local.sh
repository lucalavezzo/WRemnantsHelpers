#!/bin/bash
# Launch the 11 qT [0, 0.5] local builds of hq_btqt_s24_261215 detached; logs into the task logs/local/.
# Threads: 8 each, except the |Y| 2-2.5 bin (job0210, slowest in every past build) at 48: 128 in total.
T=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261215-cache-build
RUN=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches/hq_btqt_s24_261215
mkdir -p $T/logs/local
while read n lo hi; do
  nt=8; [ "$lo" = 700 ] && nt=48
  setsid nice -n 5 $T/scripts/local_build.sh $n $lo $hi $nt $RUN > $T/logs/local/$n.log 2>&1 < /dev/null &
  echo "$n bins $lo:$hi threads $nt pid $!"
done < $RUN/local_jobs.txt
