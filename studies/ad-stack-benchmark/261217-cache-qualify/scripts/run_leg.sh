#!/bin/bash
# run_leg.sh <leg> <threads> [out-suffix]: one live leg in the v69 container via 261216-chain-prep/scripts/env.sh
T=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261217-cache-qualify
C=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches/hq_btqt_s24_261215/merged
NTHR=$2 XROOTD_FIRST=0 exec nice -n 5 bash $T/../261216-chain-prep/scripts/env.sh \
  /usr/bin/time -v python3 $T/scripts/live_ref.py --leg $1 --card $C/hq_btqt_s24_261215.conf \
  --cache $C/hq_btqt_s24_261215.npz --out $T/verify/live_$1${3:-}.npz --threads $2
