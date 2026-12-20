#!/bin/bash
# Step 2 of L5: full-stat histmaker via chain-prep histmaker.sh (= workflows/histmaker_unfolding.sh -e ..., -j 300), timed
P=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261216-chain-prep
TAG=scetlib_dyturbo_LatticeNPLambda4Bugfix_FranksValsVars_CT18Z_N3p0LL_N2LO_adcorrHQS24
exec /usr/bin/time -v $P/scripts/env.sh bash $P/scripts/histmaker.sh $TAG hqs24adcorr
