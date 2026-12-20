#!/bin/bash
# Environment for one benchmark VARIANT, inside the v69 container. A variant is only paths:
#
#   BENCH_SCETLIB        SCETlib source tree (its setup.sh is sourced)            [required]
#   BENCH_SCETLIB_BUILD  build dir of that tree (default <tree>/build)
#   BENCH_SCETLIB_TF     optional scetlib_tf.py FILE that shadows <tree>/py/scetlib_tf.py
#                        (the Python-only MRs !43 / !47 on top of a C++ build)
#   BENCH_WREMNANTS      WRemnants tree (setup.sh: narf, rabbit, wums, PYTHONPATH)   [required]
#   BENCH_RABBIT         optional rabbit tree that replaces <wremnants>/rabbit
#   BENCH_THREADS        thread count: OPENBLAS/OMP/MKL caps (the SCETlib threads are passed
#                        to the param model explicitly by percall_bench.py)
#
# Sourced by run_bench.sh's in-container command; then `exec "$@"`.
set -e
: "${BENCH_SCETLIB:?BENCH_SCETLIB not set}"
: "${BENCH_WREMNANTS:?BENCH_WREMNANTS not set}"
: "${BENCH_THREADS:?BENCH_THREADS not set}"

source /opt/venv/bin/activate
export LHAPDF_DATA_PATH=/cvmfs/sft.cern.ch/lcg/external/lhapdfsets/current/:/usr/share/lhapdf/LHAPDF/


# WRemnants (+ narf, rabbit, wums). A worktree may lack the wums submodule: fall back to the
# main checkout's wums, and say so (recorded in the JSON via BENCH_WUMS_FALLBACK).
source "$BENCH_WREMNANTS/setup.sh" >/dev/null 2>&1 || true
if [ ! -f "$BENCH_WREMNANTS/wums/setup.sh" ]; then
    export BENCH_WUMS_FALLBACK=/home/submit/lavezzo/alphaS/WRemnants/wums
    source "$BENCH_WUMS_FALLBACK/setup.sh" >/dev/null 2>&1 || export PYTHONPATH="$BENCH_WUMS_FALLBACK:$PYTHONPATH"
fi
if [ -n "${BENCH_RABBIT:-}" ]; then
    export RABBIT_BASE="$BENCH_RABBIT"
    export PYTHONPATH="$BENCH_RABBIT:$PYTHONPATH"
fi

# SCETlib: compiled modules, py/, prod/scetlib_run; stack limit.
export SCETLIB_BUILD="${BENCH_SCETLIB_BUILD:-$BENCH_SCETLIB/build}"
source "$BENCH_SCETLIB/setup.sh" >/dev/null
if [ -n "${BENCH_SCETLIB_TF:-}" ]; then
    [ -f "$BENCH_SCETLIB_TF" ] || { echo "BENCH_SCETLIB_TF=$BENCH_SCETLIB_TF is not a file" >&2; exit 2; }
    _shadow=$(mktemp -d /tmp/bench_scetlib_tf.XXXXXX)
    ln -s "$(readlink -f "$BENCH_SCETLIB_TF")" "$_shadow/scetlib_tf.py"
    export PYTHONPATH="$_shadow:$PYTHONPATH"
fi
ulimit -s unlimited 2>/dev/null || true
# v69: XRootD must load before TensorFlow or LatticeCSTerm's lazy dataset_tools import segfaults
# (261216-chain-prep finding). sitecustomize.py imports it at interpreter start. No code change.
export PYTHONPATH="/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261217-percall-timings/scripts/xrootd_first:$PYTHONPATH"

# BLAS/OpenMP threads. A real fit gets them from narf/setup.sh (sourced above via WRemnants):
# OMP_NUM_THREADS=1 and OPENBLAS_NUM_THREADS=min(nproc --all, 64). Keep that (fidelity to the
# fit), but never above BENCH_THREADS: OpenBLAS's own default is one thread per hardware thread
# (768 here, whatever the affinity mask), which oversubscribes a small core set and, over a few
# processes, hits the 32768-per-user thread ceiling (2026-12-15 cache-build incident).
export BENCH_SETUP_OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-unset}" BENCH_SETUP_OMP_NUM_THREADS="${OMP_NUM_THREADS:-unset}"
_ob=${OPENBLAS_NUM_THREADS:-$BENCH_THREADS}
export OPENBLAS_NUM_THREADS=$(( _ob < BENCH_THREADS ? _ob : BENCH_THREADS ))
export MKL_NUM_THREADS=$OPENBLAS_NUM_THREADS
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}
set +e
exec "$@"
