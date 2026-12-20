#!/bin/bash
# Build one SCETlib benchmark variant tree in the v69 image and run its fast tests.
#
#   build_variant.sh <V> [build|ctest|both]     V in F M P H MPH
#
# Tree: /work/submit/lavezzo/alphaS/bench-scetlib-<V> (git worktree of scetlib-cms, branch bench-<V>).
# Same configure as testing/ci/compile.sh (what the cache tree scetlib-s24-cache was built with via
# workflows/scetlibCacheCondor.sh build), but -j 16 instead of -j $(nproc), and pinned to 16 cores
# (the node is shared). clad: the pinned 405bfe86 install in scetlib-cms/.work/clad-install (all
# bench branches carry afaf4b08's bootstrap.sh unchanged). Beamfunc sets are symlinked from the
# reference tree, as the condor wrapper's `build` does.
set -euo pipefail
V=$1; what=${2:-both}
SRC=/work/submit/lavezzo/alphaS/bench-scetlib-$V
REF=/work/submit/lavezzo/alphaS/scetlib-cms
CLAD=$REF/.work/clad-install
IMAGE=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69
TASK=$(cd "$(dirname "$0")/.." && pwd)
LOGS=$TASK/logs
CORES=${CORES:-4-11,19-25,27}   # 16 physical cores that were idle at 07:40 12-16
NT=16
[ -d "$SRC" ] || { echo "no tree $SRC" >&2; exit 1; }
mkdir -p "$LOGS" "$SRC/share/scetlib/beamfunc"
for d in "$REF"/share/scetlib/beamfunc/*_beamfunc; do
    ln -sfn "$d" "$SRC/share/scetlib/beamfunc/$(basename "$d")"
done
envs="export OPENBLAS_NUM_THREADS=$NT OMP_NUM_THREADS=$NT MKL_NUM_THREADS=$NT TF_NUM_INTRAOP_THREADS=$NT TF_NUM_INTEROP_THREADS=2"
run() {  # $1 = log, $2 = commands
    local rc=0
    echo "[$(date -Is)] $V: $1 on cores $CORES, HEAD $(git -C "$SRC" rev-parse --short=8 HEAD)" | tee -a "$LOGS/$1"
    taskset -c "$CORES" singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs "$IMAGE" bash -c "
        set -e; source /opt/venv/bin/activate; $envs
        export LHAPDF_DATA_PATH=/cvmfs/sft.cern.ch/lcg/external/lhapdfsets/current/:/usr/share/lhapdf/LHAPDF/
        echo nproc=\$(nproc); cd '$SRC'; $2" >> "$LOGS/$1" 2>&1 || rc=$?
    echo "[$(date -Is)] $V: $1 rc=$rc" | tee -a "$LOGS/$1"
    return $rc
}
if [ "$what" = build ] || [ "$what" = both ]; then
    run "build_$V.log" "
        cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
          -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ \
          -Dscetlib_enable_clad=ON -DCLAD_INSTALL_DIR='$CLAD' \
          -Dscetlib_DATA_DIR='$SRC/share/scetlib' \
          -Dscetlib_enable_doxygen=OFF -Dscetlib_enable_mathematica=OFF
        /usr/bin/time -v cmake --build build -j $NT --target scetlib scetlib-py scetlib-testing scetlib-beamfunc-make-grids"
fi
if [ "$what" = ctest ] || [ "$what" = both ]; then
    run "ctest_fast_$V.log" "export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 TF_NUM_INTRAOP_THREADS=4; source setup.sh; cd build/testing && /usr/bin/time -v ctest -L fast -j 4 --output-on-failure"
fi
