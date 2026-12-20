# env_incontainer.sh <mode: exact|gn>  -- source inside the v69 image.
# The benchmark environment of 261219-recipe-retime (MPH SCETlib; exact = bench-wrem + py43 = E1's stack,
# gn = bench-wrem-gn + py4347 = G3's stack), XRootD-before-TF sitecustomize, no counting shim.
MODE=${1:-exact}
B=/work/submit/lavezzo/alphaS
SL=$B/bench-scetlib-MPH
if [ "$MODE" = gn ]; then WREM=$B/bench-wrem-gn OVL=py4347; else WREM=$B/bench-wrem OVL=py43; fi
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
# XRootD must load before TF in v69 with --lattice (knowledge/10_environment/runtime_bootstrap.md)
export PYTHONPATH="/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261216-chain-prep/scripts/xrootd_first:$PYTHONPATH"
ulimit -s unlimited 2>/dev/null || true
export OPENBLAS_NUM_THREADS=64 MKL_NUM_THREADS=64
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1} PYTHONUNBUFFERED=1 TF_CPP_MIN_LOG_LEVEL=2 CUBACORES=1
# fitterAD.sh from the working tree
export PATH=/home/submit/lavezzo/alphaS/WRemnantsHelpers/workflows:$PATH
