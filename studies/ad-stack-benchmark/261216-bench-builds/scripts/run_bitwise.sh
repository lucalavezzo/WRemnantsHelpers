#!/bin/bash
# Run bitwise_eval.py for one variant on the given shards (v69 container, 16 pinned cores).
#
#   run_bitwise.sh <V> <tag> [py43|py4347|-] [EXTRA_ENV...]
#
# V in F M P H MPH; the optional overlay puts bench-scetlib-<V>/pyovl/<ovl>/scetlib_tf.py first on
# PYTHONPATH (how a run selects !43 / !43+!47). EXTRA_ENV e.g. SCETLIB_MUF_SHARED=0.
set -euo pipefail
V=$1; TAG=$2; OVL=${3:--}; shift 3 || shift $#
EXTRA="$*"
SRC=/work/submit/lavezzo/alphaS/bench-scetlib-$V
WREM=/work/submit/lavezzo/alphaS/bench-wrem
TASK=$(cd "$(dirname "$0")/.." && pwd)
RUN=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches/hq_btqt_s24_261215
OUT=$TASK/bitwise; mkdir -p "$OUT" "$TASK/logs/bitwise"
SHARDS=${SHARDS:-"job0001_b1-2 job0004_b4-8"}
CORES=${CORES:-4-11,19-25,27}
IMAGE=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69
ovl=""; [ "$OVL" != "-" ] && ovl="export PYTHONPATH=$SRC/pyovl/$OVL:\$PYTHONPATH;"
for s in $SHARDS; do
    log=$TASK/logs/bitwise/${TAG}_$s.log
    echo "[$(date -Is)] $TAG $s cores=$CORES ovl=$OVL extra='$EXTRA'" > "$log"
    taskset -c "$CORES" singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs "$IMAGE" bash -c "
        set -e; source /opt/venv/bin/activate
        export OPENBLAS_NUM_THREADS=16 OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 TF_NUM_INTRAOP_THREADS=16 TF_NUM_INTEROP_THREADS=2
        export LHAPDF_DATA_PATH=/cvmfs/sft.cern.ch/lcg/external/lhapdfsets/current/:/usr/share/lhapdf/LHAPDF/
        source '$SRC/setup.sh'; $ovl
        export PYTHONPATH=$WREM:\$PYTHONPATH
        ${EXTRA:+export $EXTRA;}
        cd '$TASK'
        /usr/bin/time -v python3 scripts/bitwise_eval.py --shard '$RUN/shards/$s.npz' --conf '$RUN/runcard.conf' \
            --out '$OUT/${TAG}_$s.npz' --threads 16 --label '${TAG}_$s'" >> "$log" 2>&1 \
        && echo "[$(date -Is)] rc=0" >> "$log" || { echo "[$(date -Is)] rc=$?" >> "$log"; exit 1; }
done
