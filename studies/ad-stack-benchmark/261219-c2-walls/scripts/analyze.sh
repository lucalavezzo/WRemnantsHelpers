#!/bin/bash
# analyze.sh : run analyze_plot.py in the v69 container (bench-wrem-c2 tree = the c2 commit's rows/scales)
singularity exec --bind /work/,/home/,/ceph/,/cvmfs/ /cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69 bash -c "
source /opt/venv/bin/activate
export PYTHONPATH=/work/submit/lavezzo/alphaS/bench-wrem-c2/rabbit:/work/submit/lavezzo/alphaS/bench-wrem-c2:/work/submit/lavezzo/alphaS/bench-wrem-c2/wums:\$PYTHONPATH
export CUDA_VISIBLE_DEVICES= TF_CPP_MIN_LOG_LEVEL=3
python3 /home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261219-c2-walls/scripts/analyze_plot.py" 2>&1 | grep -v -E "cuInit|cuda|TF-TRT|oneDNN|^WARNING: All log|absl"
