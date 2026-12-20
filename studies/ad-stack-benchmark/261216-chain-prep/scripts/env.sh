#!/bin/bash
# env.sh <cmd...> : run <cmd> INSIDE the v69 container (4d33086f) with
#   WRemnants = worktree WRemnants-hq-names (main cccade8b + #808 12f56654; rabbit fdb007ca)
#   SCETlib   = /work/submit/lavezzo/alphaS/scetlib-s24-cache/build (READ-ONLY; the tree the cache was built with)
# Threads capped (node shared, heavily loaded): NTHR (default 16) for OpenBLAS/OMP/MKL/TF.
T=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261216-chain-prep
IMG=${IMG:-/cvmfs/unpacked.cern.ch/.flat/4d/4d33086f951eda0d37de07e435ecc5652a376166f9c418bac4ebfd162c83aa8d}
if [[ -z "${SINGULARITY_CONTAINER:-}" && ! -d /.singularity.d ]]; then
  exec singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs "$IMG" bash "$T/scripts/env.sh" "$@"
fi
set -e
source /opt/venv/bin/activate
W=${W:-/work/submit/lavezzo/alphaS/WRemnants-hq-names}
SL=${SL:-/work/submit/lavezzo/alphaS/scetlib-s24-cache}
source $W/setup.sh > /dev/null 2>&1 || true
source $SL/setup.sh > /dev/null 2>&1 || true
# v69: XRootD must be loaded before TensorFlow, or LatticeCSTerm's lazy dataset_tools import segfaults
# (XrdTlsContext static init vs TF's BoringSSL). xrootd_first/sitecustomize.py imports it at interpreter start.
[ "${XROOTD_FIRST:-1}" = 1 ] && export PYTHONPATH="$T/scripts/xrootd_first:$PYTHONPATH"
export CUBACORES=1 PYTHONUNBUFFERED=1 TF_CPP_MIN_LOG_LEVEL=2
N=${NTHR:-16}
export OPENBLAS_NUM_THREADS=$N OMP_NUM_THREADS=$N MKL_NUM_THREADS=$N TF_NUM_INTRAOP_THREADS=$N TF_NUM_INTEROP_THREADS=2
ulimit -s unlimited 2>/dev/null || true
echo "[env] $(date -Is) WREM_BASE=$WREM_BASE @ $(git -C $W rev-parse --short HEAD) rabbit $(git -C $W/rabbit rev-parse --short HEAD) SCETLIB_BUILD=$SCETLIB_BUILD @ $(git -C $SL rev-parse --short HEAD) image=${SINGULARITY_CONTAINER:-?} NTHR=$N"
# WRemnantsHelpers variables WITHOUT its setup.sh (that one sources ../WRemnants, the main checkout, not the worktree)
export MY_WORK_DIR=/home/submit/lavezzo/alphaS/WRemnantsHelpers MY_OUT_DIR=${MY_OUT_DIR:-/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/}
export PATH="$MY_WORK_DIR/bin:$MY_WORK_DIR/workflows:$PATH"
cd $W
exec "$@"
