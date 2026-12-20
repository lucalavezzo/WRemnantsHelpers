#!/bin/bash
# fit_incontainer.sh <run> <outdir> <membind-arg for numactl>   (inside v69, already under taskset)
# Environment recipe = 261218-timed-fits/scripts/fit_incontainer.sh (same shim, THP off, perf stat, time -v).
# The rabbit command = fitterAD.sh's main call MINUS the post-fit (no -m Project/impacts/hists) and with --noHessian
# --noEDM: this task measures minimisation only (convergence, iterations, minimum).
set -e
RUN=$1 OUT=$2 MEMB=$3
T=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261219-gn-convergence
TF=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261218-timed-fits
source $T/scripts/runs.sh
SL=$B/bench-scetlib-MPH OVL=${ROVL[$RUN]} WREM=${RWREM[$RUN]}
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS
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
export PYTHONPATH="$SL/pyovl/$OVL:$PYTHONPATH"
export PYTHONPATH="$TF/scripts/shim:$PYTHONPATH"
export BENCH_COUNT_FILE=$OUT/counts.txt
: > "$BENCH_COUNT_FILE"
ulimit -s unlimited 2>/dev/null || true
export OPENBLAS_NUM_THREADS=64 MKL_NUM_THREADS=64
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1} PYTHONUNBUFFERED=1 TF_CPP_MIN_LOG_LEVEL=2 CUBACORES=1
echo "[bench] run=$RUN host=$(hostname) date=$(date -Is) affinity=$(grep Cpus_allowed_list /proc/self/status | cut -f2) membind='$MEMB'"
echo "[bench] loadavg_start=$(cat /proc/loadavg)"
echo "[bench] scetlib=$SL @ $(git -C $SL rev-parse --short HEAD) overlay=$OVL wremnants=$WREM @ $(git -C $WREM rev-parse --short HEAD) rabbit @ $(git -C $WREM/rabbit rev-parse --short HEAD)"
python3 -c 'import scetlib_tf, rabbit; print("[bench] scetlib_tf", scetlib_tf.__file__); print("[bench] rabbit", rabbit.__file__)'
for n in 0 1; do grep -E "MemFree|Inactive\(file\)" /sys/devices/system/node/node$n/meminfo | sed 's/^/[bench] /'; done
lat=wremnants.postprocessing.scetlib_ad.lattice_cs_term
cmd="rabbit_fit.py $CARD --jitCompile off -o $OUT -t 0 --postfix $RUN --noHessian --noEDM \
--regularizationStrength 8 -r ${lat}.LatticeCSTerm ${lat}.LatticeCSTermMapping"
if [ "${RCON[$RUN]}" = 1 ]; then
  cmd="$cmd --constraints wremnants.postprocessing.scetlib_ad.np_damping_wall.NPDomainConstraints margin=0 \
--minimizerMethod trust-constr --earlyStopping -1 --maxRestarts 0 --minimizerGtol 1e-6 \
--minimizerXtol 1e-10 --minimizerBarrierTol 1e-9 --minimizerMaxiter 600"
else
  cmd="$cmd --precondition --preconditionParams .* --preconditionBlocks none --preconditionTransform spectral"
fi
cmd="$cmd --snapshotFile $OUT/snapshot_fitresults_$RUN.hdf5 --snapshotInterval 0.25 \
--paramModel wremnants.postprocessing.scetlib_ad.SCETlibADParamModel cache=$CACHE/cache.npz conf=$CACHE/cache.conf \
threads=$THR signal_proc=Z -v 4 --freezeParameters lambda4_nu ${REXTRA[$RUN]}"
set -f
echo "$cmd"
echo "[bench] perf_start_epoch=$(date +%s.%N)"
set +e
python3 $TF/scripts/thp_off_exec.py numactl $MEMB \
  perf stat -I 10000 -x, -e task-clock,cycles:u,instructions:u -o $OUT/perf_interval.csv -- \
  /usr/bin/time -v -o $OUT/time_v.txt $cmd
rc=$?
echo "[bench] perf_end_epoch=$(date +%s.%N) rc=$rc"
echo "[bench] loadavg_end=$(cat /proc/loadavg)"
sed 's/^/[time] /' $OUT/time_v.txt
exit $rc
