#!/bin/bash
# Step 3b: load check (NOT a fit): chain-prep model_test.sh = fitterAD's main rabbit_fit call with --noFit --noHessian --noEDM,
# 128 threads, gated
P=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261216-chain-prep
G=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/alphas-scan-discontinuity/scripts/mem_gate.sh
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS
CARD=$CE/261217_Z_2D_card_hqs24/ZMassDilepton_ptll_yll_adexclpdf/ZMassDilepton.hdf5
OUT=$CE/261217_chain_run/model_test
mkdir -p $OUT
DONE_RE="Exit status|Traceback|Killed" NTHR=128 $G 330 $OUT/model_test.log -- \
    $P/scripts/env.sh bash $P/scripts/model_test.sh $CARD $CE/261217_chain_run/fitlink $OUT 128
