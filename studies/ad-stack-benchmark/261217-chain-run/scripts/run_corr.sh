#!/bin/bash
# Step 1 of L5: massive theory correction from the merged hq_btqt_s24_261215 cache (chain-prep make_corr.sh, 128 threads, gated)
P=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261216-chain-prep
G=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/alphas-scan-discontinuity/scripts/mem_gate.sh
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS
TAG=scetlib_dyturbo_LatticeNPLambda4Bugfix_FranksValsVars_CT18Z_N3p0LL_N2LO_adcorrHQS24
OUT=$CE/261217_theorycorr_hqs24
DONE_RE="evaluated   1/40|Traceback|Killed" NTHR=128 $G 260 $OUT/make_corr.log -- \
    $P/scripts/env.sh bash $P/scripts/make_corr.sh $CE/261217_chain_run/fitlink $OUT $TAG 128
