#!/bin/bash
# analyze.sh <runs...> : run analyze.py in the v69 container -> stdout JSON
taskset -c 576-607 singularity exec --bind /work/,/home/,/ceph/,/cvmfs/ /cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69 bash -c "
source /opt/venv/bin/activate
export PYTHONPATH=/work/submit/lavezzo/alphaS/bench-wrem/rabbit:/work/submit/lavezzo/alphaS/bench-wrem:/home/submit/lavezzo/alphaS/WRemnants/wums:\$PYTHONPATH
python3 /home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261219-recipe-retime/scripts/analyze.py $*" 2>&1 | grep -v -E "cuInit|cuda|TF-TRT|oneDNN|^WARNING: All log|absl"
