#!/bin/bash
# card.sh <histmaker.hdf5> <outdir> [extra setupRabbit args...]
# Arne's Stage 22/23 setupRabbit command (his collider card's meta_info) VERBATIM except -i/-o: corr-based PDF/alpha_s
# templates (needs the correction name to prefix-extend the FranksValsVars sidecars), all CT18Z PDF/alpha_s and SCETlib
# NP/TNP/scale templates excluded (the AD param model supplies them). Same as the nominal 260916_Z_2D_card_adcorr recipe.
# There is no workflows/ helper for the AD card (workflows/fitter.sh's setup stage passes --pdfUncFromCorr, which main's
# setupRabbit does not have). Run via env.sh.
set -e
IN=${1:?histmaker hdf5}; OUT=${2:?outdir}; shift 2
mkdir -p $OUT
python3 -u scripts/rabbit/setupRabbit.py -i "$IN" -o "$OUT" --fitvar 'ptll-yll' --noi alphaS --npUnc none \
  --axlim ptll 0j 44j --postfix adexclpdf --realData \
  --excludeNuisances '^(resumTNP|scetlibNP|resumScaleZ|resumFOScaleZ|resumTransitionFOScale|scetlib_dyturbo.*pdfas.*|scetlib_dyturbo.*CT18Z.*pdfvars.*)' \
  --storeResponseMatrix --pseudoData nominal -v 3 --responseMatrixGenBinning response "$@"
