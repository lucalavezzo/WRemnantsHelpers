#!/bin/bash
# model_test.sh <card> <cachedir> <outdir> [threads]
# NOT a fit: fitterAD.sh's main rabbit_fit.py call (--constraints --lattice, same constraint/lattice/model args) with
# --noFit --noHessian --noEDM and no post-fit, so rabbit builds the SCETlibADParamModel (65-param registry,
# _check_no_inert_params, anchor/config checks against the card), NPDomainConstraints (softplus all-Y) and the
# LatticeCSTerm on the HQ cache, evaluates the prefit once and exits. Run via env.sh.
set -f
CARD=${1:?card}; C=${2:?cachedir}; OUT=${3:?outdir}; THR=${4:-16}
mkdir -p $OUT
lat=wremnants.postprocessing.scetlib_ad.lattice_cs_term
/usr/bin/time -v rabbit_fit.py $CARD --jitCompile off -o $OUT -t 0 --postfix modeltest --noFit --noHessian --noEDM \
  --regularizationStrength 8 -r ${lat}.LatticeCSTerm ${lat}.LatticeCSTermMapping \
  --constraints wremnants.postprocessing.scetlib_ad.np_damping_wall.NPDomainConstraints margin=0 \
  --minimizerMethod trust-constr --earlyStopping -1 --maxRestarts 0 --minimizerGtol 1e-6 \
  --minimizerXtol 1e-10 --minimizerBarrierTol 1e-9 --minimizerMaxiter 600 \
  --paramModel wremnants.postprocessing.scetlib_ad.SCETlibADParamModel cache=$C/cache.npz conf=$C/cache.conf \
  threads=$THR signal_proc=Z -v 4 --freezeParameters lambda4_nu
