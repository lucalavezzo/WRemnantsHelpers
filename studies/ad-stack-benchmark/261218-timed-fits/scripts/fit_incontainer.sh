#!/bin/bash
# fit_incontainer.sh <label> <scetlib tree> <overlay: none|py43|py4347> <wremnants tree> <gn: 0|1> <outdir>
# Runs INSIDE the v69 container (already under taskset -c 0-127 from run_fit.sh). Environment = one benchmark variant
# (261216-bench-builds Result §1 recipe), then ONE fit:
#   thp_off_exec (THP off) -> numactl --membind=0 -> perf stat -I 10 s (task-clock, cycles:u, instructions:u)
#   -> /usr/bin/time -v -> workflows/fitterAD.sh <card> --constraints --lattice  (no --computeSaturatedProjectionTests:
#   no saturated sub-fit; one rabbit_fit.py call = minimisation + post-fit Hessian/covariance + impacts + hists)
# The only difference between variants: the paths, and for GN rows --minimizerParamModelCurvature approximate.
set -e
LABEL=$1 SL=$2 OVL=$3 WREM=$4 GN=$5 OUT=$6
TASK=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261218-timed-fits
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS
CARD=$CE/261217_Z_2D_card_hqs24/ZMassDilepton_ptll_yll_adexclpdf/ZMassDilepton.hdf5
CACHE=$CE/261217_chain_run/fitlink
THR=128

source /opt/venv/bin/activate
export LHAPDF_DATA_PATH=/cvmfs/sft.cern.ch/lcg/external/lhapdfsets/current/:/usr/share/lhapdf/LHAPDF/
source "$WREM/setup.sh" >/dev/null 2>&1 || true
if [ ! -f "$WREM/wums/setup.sh" ]; then   # bench-wrem* have no wums submodule (as 261217-percall-timings)
    source /home/submit/lavezzo/alphaS/WRemnants/wums/setup.sh >/dev/null 2>&1 \
        || export PYTHONPATH="/home/submit/lavezzo/alphaS/WRemnants/wums:$PYTHONPATH"
fi
export SCETLIB_BUILD=$SL/build
source "$SL/setup.sh" >/dev/null
if [ "$OVL" != none ]; then
    f=$SL/pyovl/$OVL/scetlib_tf.py
    [ -f "$f" ] || { echo "no overlay $f" >&2; exit 2; }
    export PYTHONPATH="$SL/pyovl/$OVL:$PYTHONPATH"
fi
export PYTHONPATH="$TASK/scripts/shim:$PYTHONPATH"   # XRootD-first + SCETlib call counters
export BENCH_COUNT_FILE=$OUT/counts.txt
: > "$BENCH_COUNT_FILE"
ulimit -s unlimited 2>/dev/null || true
_ob=${OPENBLAS_NUM_THREADS:-$THR}
export OPENBLAS_NUM_THREADS=$(( _ob < THR ? _ob : THR )) MKL_NUM_THREADS=${OPENBLAS_NUM_THREADS}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1} PYTHONUNBUFFERED=1 TF_CPP_MIN_LOG_LEVEL=2 CUBACORES=1

echo "[bench] label=$LABEL host=$(hostname) date=$(date -Is) nproc=$(nproc) affinity=$(grep Cpus_allowed_list /proc/self/status | cut -f2)"
echo "[bench] loadavg_start=$(cat /proc/loadavg)"
echo "[bench] scetlib=$SL @ $(git -C $SL rev-parse --short HEAD) overlay=$OVL wremnants=$WREM @ $(git -C $WREM rev-parse --short HEAD) rabbit @ $(git -C $WREM/rabbit rev-parse --short HEAD) gn=$GN"
python3 -c 'import scetlib_tf, rabbit, wremnants; print("[bench] scetlib_tf", scetlib_tf.__file__); print("[bench] rabbit", rabbit.__file__); print("[bench] wremnants", wremnants.__file__)'
echo "[bench] OPENBLAS=$OPENBLAS_NUM_THREADS OMP=$OMP_NUM_THREADS image=${SINGULARITY_CONTAINER:-?}"
grep -E "MemFree|FilePages" /sys/devices/system/node/node0/meminfo | sed 's/^/[bench] /'

extra="threads=$THR signal_proc=Z -v 4 --freezeParameters lambda4_nu"
[ "$GN" = 1 ] && extra="$extra --minimizerParamModelCurvature approximate"

echo "[bench] perf_start_epoch=$(date +%s.%N)"
set +e
python3 $TASK/scripts/thp_off_exec.py numactl --membind=0 \
  perf stat -I 10000 -x, -e task-clock,cycles:u,instructions:u -o $OUT/perf_interval.csv -- \
  /usr/bin/time -v -o $OUT/time_v.txt \
  bash /home/submit/lavezzo/alphaS/WRemnantsHelpers/workflows/fitterAD.sh $CARD -c $CACHE -o $OUT -p $LABEL \
     --constraints --lattice -f "$extra"
rc=$?
echo "[bench] perf_end_epoch=$(date +%s.%N) rc=$rc"
echo "[bench] loadavg_end=$(cat /proc/loadavg)"
cat $OUT/time_v.txt | sed 's/^/[time] /'
exit $rc
