#!/bin/bash
# fit_incontainer.sh <run S0|S1> <outdir>   (inside v69, already under taskset -c 0-127)
# Environment = 261218-timed-fits/scripts/fit_incontainer.sh verbatim (same shim: XRootD-first + SCETlib call
# counters; THP off; membind 0; perf stat -I 10 s; /usr/bin/time -v; threads=128; same -f tokens as E0/E1).
# The rabbit call = workflows/fitterAD.sh's saturated step, via its own --saturated-from <main fitresults>:
#   rabbit_fit.py <card> ... $precond_arg -m Project ch0 ptll --computeSaturatedProjectionTests --computeHistErrors
#   --saveHists $lattice_arg $constraints_arg --minimizerWarmStart auto --minimizerGtol 1e-5 --snapshotFile ...
#   $model_arg $extra_fit --externalPostfit <main fitresults> --noFit
# S1 = MPH + py43 (E1's stack) warm from E1; S0 = F (no overlay) warm from E0. Only the build and the source differ.
set -e
RUN=$1 OUT=$2
TF=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261218-timed-fits
B=/work/submit/lavezzo/alphaS
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS
case $RUN in
  S1) SL=$B/bench-scetlib-MPH OVL=py43 SRC=$CE/261218_timed_fits/E1/fitresults_E1.hdf5 ;;
  S0) SL=$B/bench-scetlib-F   OVL=none SRC=$CE/261218_timed_fits/E0/fitresults_E0.hdf5 ;;
  *) echo "unknown run $RUN" >&2; exit 2 ;;
esac
WREM=$B/bench-wrem
CARD=$CE/261217_Z_2D_card_hqs24/ZMassDilepton_ptll_yll_adexclpdf/ZMassDilepton.hdf5
CACHE=$CE/261217_chain_run/fitlink
THR=128
source /opt/venv/bin/activate
export LHAPDF_DATA_PATH=/cvmfs/sft.cern.ch/lcg/external/lhapdfsets/current/:/usr/share/lhapdf/LHAPDF/
source "$WREM/setup.sh" >/dev/null 2>&1 || true
if [ ! -f "$WREM/wums/setup.sh" ]; then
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
export PYTHONPATH="$TF/scripts/shim:$PYTHONPATH"
export BENCH_COUNT_FILE=$OUT/counts.txt
: > "$BENCH_COUNT_FILE"
ulimit -s unlimited 2>/dev/null || true
_ob=${OPENBLAS_NUM_THREADS:-$THR}
export OPENBLAS_NUM_THREADS=$(( _ob < THR ? _ob : THR )) MKL_NUM_THREADS=${OPENBLAS_NUM_THREADS}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1} PYTHONUNBUFFERED=1 TF_CPP_MIN_LOG_LEVEL=2 CUBACORES=1
echo "[bench] run=$RUN src=$SRC host=$(hostname) date=$(date -Is) nproc=$(nproc) affinity=$(grep Cpus_allowed_list /proc/self/status | cut -f2)"
echo "[bench] loadavg_start=$(cat /proc/loadavg)"
echo "[bench] scetlib=$SL @ $(git -C $SL rev-parse --short HEAD) overlay=$OVL wremnants=$WREM @ $(git -C $WREM rev-parse --short HEAD) rabbit @ $(git -C $WREM/rabbit rev-parse --short HEAD)"
python3 -c 'import scetlib_tf, rabbit, wremnants; print("[bench] scetlib_tf", scetlib_tf.__file__); print("[bench] rabbit", rabbit.__file__); print("[bench] wremnants", wremnants.__file__)'
echo "[bench] OPENBLAS=$OPENBLAS_NUM_THREADS OMP=$OMP_NUM_THREADS image=${SINGULARITY_CONTAINER:-?}"
for n in 0 1; do grep -E "MemFree|Inactive\(file\)" /sys/devices/system/node/node$n/meminfo | sed 's/^/[bench] /'; done
extra="threads=$THR signal_proc=Z -v 4 --freezeParameters lambda4_nu"
echo "[bench] perf_start_epoch=$(date +%s.%N)"
set +e
python3 $TF/scripts/thp_off_exec.py numactl --membind=0 \
  perf stat -I 10000 -x, -e task-clock,cycles:u,instructions:u -o $OUT/perf_interval.csv -- \
  /usr/bin/time -v -o $OUT/time_v.txt \
  bash /home/submit/lavezzo/alphaS/WRemnantsHelpers/workflows/fitterAD.sh $CARD -c $CACHE -o $OUT -p $RUN \
     --constraints --lattice --saturated-from $SRC -f "$extra"
rc=$?
echo "[bench] perf_end_epoch=$(date +%s.%N) rc=$rc (perf's rc: meaningless; read Exit status below)"
echo "[bench] loadavg_end=$(cat /proc/loadavg)"
sed 's/^/[time] /' $OUT/time_v.txt
exit $rc
