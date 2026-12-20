#!/bin/bash
# #806's approximate-curvature test in script mode (prints every check), on build <V> with the py4347 overlay,
# legacy = the stock and the py43 scetlib_tf.py of the same build, part 3 on a real 65-parameter shard.
V=${1:-F}
TASK=$(cd "$(dirname "$0")/.." && pwd)
IMAGE=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69
CORES=${CORES:-12,17,18,42,71,175,203,214,218,264,266,296,311,344,356,383}
S=/work/submit/lavezzo/alphaS/bench-scetlib-$V
RUN=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches/hq_btqt_s24_261215
taskset -c "$CORES" singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs "$IMAGE" bash -c "
    source /opt/venv/bin/activate
    export OPENBLAS_NUM_THREADS=16 OMP_NUM_THREADS=16 TF_NUM_INTRAOP_THREADS=16 TF_NUM_INTEROP_THREADS=2
    export LHAPDF_DATA_PATH=/cvmfs/sft.cern.ch/lcg/external/lhapdfsets/current/:/usr/share/lhapdf/LHAPDF/
    source $S/setup.sh; export PYTHONPATH=$S/pyovl/py4347:\$PYTHONPATH
    cd /work/submit/lavezzo/alphaS/bench-wrem-gn && source setup.sh > /dev/null
    python scripts/tests/test_scetlib_ad_approximate_curvature.py \
        --legacy-scetlib-tf $S/py/scetlib_tf.py --legacy-scetlib-tf $S/pyovl/py43/scetlib_tf.py \
        --conf $RUN/runcard.conf --cache $RUN/shards/job0001_b1-2.npz" > $TASK/logs/gn_test_verbose_$V.log 2>&1
echo "rc=$?" >> $TASK/logs/gn_test_verbose_$V.log
