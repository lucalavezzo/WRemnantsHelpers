#!/bin/bash
# WRemnants unit tests for the two bench WRemnants trees (the CI's unit-test list), v69 container.
# bench-wrem-gn additionally: #806's test with scetlib_tf = F + !43 + !47 (py4347 overlay), the stock F file
# and the F + !43 file as "legacy" builds (no native switch), and part 3 on a real 65-parameter shard.
TASK=$(cd "$(dirname "$0")/.." && pwd)
IMAGE=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69
CORES=${CORES:-12,17,18,42,71,175,203,214,218,264,266,296,311,344,356,383}
F=/work/submit/lavezzo/alphaS/bench-scetlib-F
RUN=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches/hq_btqt_s24_261215
TESTS="scripts/tests/test_theory_corr_name_flags.py scripts/tests/test_production_variations.py scripts/tests/test_muon_weight_helpers.py scripts/tests/test_bsm_theory_weights.py scripts/tests/test_np_damping_wall_c2.py scripts/tests/test_np_softplus.py scripts/tests/test_scetlib_ad_hq_names.py"
for W in bench-wrem bench-wrem-gn; do
    extra=""; [ $W = bench-wrem-gn ] && extra="scripts/tests/test_scetlib_ad_approximate_curvature.py"
    log=$TASK/logs/wrem_tests_$W.log
    echo "[$(date -Is)] $W $(git -C /work/submit/lavezzo/alphaS/$W rev-parse --short=8 HEAD) rabbit $(git -C /work/submit/lavezzo/alphaS/$W/rabbit rev-parse --short=8 HEAD)" > $log
    taskset -c "$CORES" singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs "$IMAGE" bash -c "
        source /opt/venv/bin/activate
        export OPENBLAS_NUM_THREADS=16 OMP_NUM_THREADS=16 TF_NUM_INTRAOP_THREADS=16 TF_NUM_INTEROP_THREADS=2
        export LHAPDF_DATA_PATH=/cvmfs/sft.cern.ch/lcg/external/lhapdfsets/current/:/usr/share/lhapdf/LHAPDF/
        source $F/setup.sh; export PYTHONPATH=$F/pyovl/py4347:\$PYTHONPATH
        cd /work/submit/lavezzo/alphaS/$W && source setup.sh > /dev/null
        python -c 'import rabbit, scetlib_tf; print(\"rabbit\", rabbit.__file__); print(\"scetlib_tf\", scetlib_tf.__file__)'
        export SCETLIB_AD_TEST_LEGACY=$F/py/scetlib_tf.py:$F/pyovl/py43/scetlib_tf.py
        export SCETLIB_AD_TEST_CONF=$RUN/runcard.conf SCETLIB_AD_TEST_CACHE=$RUN/shards/job0001_b1-2.npz
        python -m pytest -rs -q $TESTS $extra" >> $log 2>&1
    echo "[$(date -Is)] rc=$?" >> $log
done
