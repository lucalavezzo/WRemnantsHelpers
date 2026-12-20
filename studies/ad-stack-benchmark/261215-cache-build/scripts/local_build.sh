#!/bin/bash
# Local build of ONE shard (bins LO:HI of the runcard's flat order: Q, |Y|, qT innermost) of the
# Stage 24 cache (task ad-stack-benchmark/261215-cache-build). Same recipe as a condor job
# (condor_cache_job.sh: prepare_cache.py --bins LO:HI --n-train 9, default members = 29 eig pairs +
# alphaS pair + muF), only --threads differs. Copied from qed-bprime-central/261109-bprime-cache-build.
#   local_build.sh <name e.g. job0000_b0-1> <lo> <hi> <threads> <rundir> [worksuffix]
set -uo pipefail
NAME=$1; LO=$2; HI=$3; NT=$4; RUN=$5
SRC=${SRC:-/work/submit/lavezzo/alphaS/scetlib-s24-cache}
IMG=${IMG:-/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69}
CARD=${CARD:-$RUN/runcard.conf}
WORK=$RUN/local_work${6:+_$6}
mkdir -p "$WORK" "$RUN/shards"
echo "=== local build $NAME bins $LO:$HI threads $NT card $CARD start $(date -Is) on $(hostname)"
singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs "$IMG" bash -c "
  set -e; source /opt/venv/bin/activate
  export LHAPDF_DATA_PATH=/cvmfs/sft.cern.ch/lcg/external/lhapdfsets/current/:/usr/share/lhapdf/LHAPDF/
  source $SRC/setup.sh; export TF_NUM_INTRAOP_THREADS=4 TF_NUM_INTEROP_THREADS=2
  # 2026-12-15 orchestrator: cap the BLAS/OpenMP pools (OpenBLAS defaulted to 768 threads per process and hit the
  # 32768 per-user thread ceiling when ~30 builds ran)
  export OPENBLAS_NUM_THREADS=$NT OMP_NUM_THREADS=$NT MKL_NUM_THREADS=$NT
  cd $SRC; git log -1 --format='=== commit %H'; git status --short | grep -v '^??' | head -5
  /usr/bin/time -v python3 $SRC/examples/matched_ad/prepare_cache.py --config $CARD \
     --out $WORK/$NAME --threads $NT --bins $LO:$HI --n-train 9"
rc=$?
echo "=== prepare_cache exit $rc at $(date -Is)"
[ $rc -eq 0 ] && [ -f "$WORK/$NAME.npz" ] || { echo "=== no shard produced"; exit 1; }
mv -n "$WORK/$NAME.npz" "$RUN/shards/$NAME.npz"
if [ -e "$WORK/$NAME.npz" ]; then echo "=== a shard already existed in shards/; local copy kept in $WORK"; exit 0; fi
echo "=== shard in place $(date -Is): $(ls -l $RUN/shards/$NAME.npz)"
