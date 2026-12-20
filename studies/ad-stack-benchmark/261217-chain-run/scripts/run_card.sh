#!/bin/bash
# Step 3 of L5: setupRabbit card (chain-prep card.sh = Arne's argv), timed
P=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261216-chain-prep
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS
IN=${1:-$CE/261217_histmaker_dilepton_unfolding/mz_dilepton_hqs24adcorr.hdf5}
exec /usr/bin/time -v $P/scripts/env.sh bash $P/scripts/card.sh $IN $CE/261217_Z_2D_card_hqs24
