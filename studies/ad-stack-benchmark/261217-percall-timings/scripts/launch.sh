#!/bin/bash
# launch.sh <variant> <cores> <mode> [extra percall_bench options]
#   variant: F F43 M P H MPH MPH43  (exact: rabbit main + WRemnants main+#808)
#            F4347gn M4347gn MPH4347gn (GN: rabbit-gn + WRemnants-gn, SCETlib second-order term OFF)
#   cores:   0-127 or 192-319 (the two NUMA-local 128-physical-core sets; HARD RULE)
#   mode:    full   = lg/hvp (5 points x 3 HVPs, 1 warm-up) + dense Hessian (1 warm-up, 3 at one point) + sequence
#            calls  = lg/hvp + dense Hessian (no sequence)
#            calls1 = lg/hvp + ONE dense Hessian (variants without !43: Hessians 2, 3 repeat the same 56 HVPs)
#            seqonly = the scripted sequence only (HVP counts; timing not used)
#            lghvp  = lg/hvp only
#   label suffix from $TAG (e.g. TAG=alone / conc).
# Real benchmark setup: merged hq_btqt_s24_261215 cache (chain-run fitlink), the real reco card, the chain-run
# model-test model spec (signal_proc=Z, threads=128), lattice + softplus NPDomainConstraints, lambda4_nu frozen.
set -euo pipefail
V=$1; CORES=$2; MODE=$3; shift 3
S=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261217-percall-timings/scripts
W=/work/submit/lavezzo/alphaS
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS
CACHE=$CE/261217_chain_run/fitlink/cache.npz
CARD=$CE/261217_Z_2D_card_hqs24/ZMassDilepton_ptll_yll_adexclpdf/ZMassDilepton.hdf5
lat=wremnants.postprocessing.scetlib_ad.lattice_cs_term
RARGS="--regularizationStrength 8 -r ${lat}.LatticeCSTerm ${lat}.LatticeCSTermMapping --constraints wremnants.postprocessing.scetlib_ad.np_damping_wall.NPDomainConstraints margin=0 --freezeParameters lambda4_nu"

gn=false
case $V in
  F|M|P|H|MPH) B=$V; OVL=;;
  F43|MPH43)   B=${V%43}; OVL=py43;;
  F4347gn|M4347gn|MPH4347gn) B=${V%4347gn}; OVL=py4347; gn=true;;
  *) echo "unknown variant $V" >&2; exit 2;;
esac
VARGS=(--scetlib $W/bench-scetlib-$B)
[ -n "$OVL" ] && VARGS+=(--scetlib-tf $W/bench-scetlib-$B/pyovl/$OVL/scetlib_tf.py)
EXTRA=()
if $gn; then
  VARGS+=(--wremnants $W/bench-wrem-gn --rabbit $W/bench-rabbit-gn); EXTRA+=(--second-order off)
else
  VARGS+=(--wremnants $W/bench-wrem --rabbit $W/bench-rabbit-main)
fi
case $MODE in
  full)  EXTRA+=(--seq-iters 4 --seq-cg 6 --seq-reject-every 2 --seq-hess 3);;
  calls) EXTRA+=(--skip seq);;
  calls1) EXTRA+=(--skip seq --hess-repeat 1);;
  seqonly) EXTRA+=(--skip lg,hvp,hess --seq-iters 4 --seq-cg 6 --seq-reject-every 2 --seq-hess 3);;
  lghvp) EXTRA+=(--skip hess,seq);;
  *) echo "unknown mode $MODE" >&2; exit 2;;
esac
free -g | sed -n 2p
exec $S/run_bench.sh --label "${V}_${TAG:-run}" --cores "$CORES" "${VARGS[@]}" --cache $CACHE --card $CARD -- \
  --pm-args "signal_proc=Z" --rabbit-args="$RARGS" \
  --reps 5 --warmup 1 --hvp-per-point 3 --hess-reps 1 --hess-warmup ${HESS_WARMUP:-0} --hess-repeat 3 --thp ${THP:-off} --membind ${MEMBIND:-local} "${EXTRA[@]}" "$@"
