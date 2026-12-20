#!/bin/bash
# run_incontainer.sh <label: DEF|GN> <outdir>  (inside v69, already under taskset)
# Runs workflows/fitterAD.sh (working tree) once, as a user would, under THP off + numactl membind 0 + /usr/bin/time -v.
# DEF = default two-leg (exact 40 -> precond exact), E1's stack (bench-wrem + py43).
# GN  = --gauss-newton (GN 200 -> precond exact), G3's stack (bench-wrem-gn + py4347), both legs in it.
# No saturated step (time); model spec = E1's.
LABEL=$1 OUT=$2
T=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261220-fitterad-two-leg
TF=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261218-timed-fits
case $LABEL in DEF) MODE=exact; XARGS="";; GN) MODE=gn; XARGS="--gauss-newton";; *) echo bad label; exit 2;; esac
source $T/scripts/env_incontainer.sh $MODE
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS
CARD=$CE/261217_Z_2D_card_hqs24/ZMassDilepton_ptll_yll_adexclpdf/ZMassDilepton.hdf5
CACHE=$CE/261217_chain_run/fitlink
echo "[run] label=$LABEL host=$(hostname) date=$(date -Is) affinity=$(grep Cpus_allowed_list /proc/self/status | cut -f2) nproc=$(nproc)"
echo "[run] loadavg_start=$(cat /proc/loadavg)"
echo "[run] scetlib=$SCETLIB_BUILD overlay=$MODE wremnants=$WREM_BASE @ $(git -C $WREM_BASE rev-parse --short HEAD) rabbit @ $(git -C $WREM_BASE/rabbit rev-parse --short HEAD) fitterAD=$(which fitterAD.sh)"
python3 -c 'import scetlib_tf, rabbit; print("[run] scetlib_tf", scetlib_tf.__file__); print("[run] rabbit", rabbit.__file__)'
python3 $TF/scripts/thp_off_exec.py numactl --membind=0 \
  /usr/bin/time -v -o $OUT/time_v.txt \
  bash $(which fitterAD.sh) $CARD -c $CACHE -o $OUT -p $LABEL --constraints --lattice $XARGS \
  -f "threads=128 signal_proc=Z -v 4 --freezeParameters lambda4_nu"
rc=$?
echo "[run] end date=$(date -Is) rc=$rc loadavg_end=$(cat /proc/loadavg)"
sed 's/^/[time] /' $OUT/time_v.txt
exit $rc
