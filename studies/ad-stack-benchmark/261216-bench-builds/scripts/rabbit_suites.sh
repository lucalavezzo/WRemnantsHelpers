#!/bin/bash
# rabbit test suite (one pytest process per file, 4 at a time, 4 threads each) for both bench rabbit trees,
# one after the other, pinned to 16 physical cores disjoint from the SCETlib build's.
TASK=$(cd "$(dirname "$0")/.." && pwd)
IMAGE=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69
CORES=${CORES:-32-37,39-41,44,46,48-52}
for t in main gn; do
    echo "[$(date -Is)] rabbit $t start (cores $CORES)"
    taskset -c "$CORES" singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs "$IMAGE" \
        bash "$TASK/scripts/rabbit_run_suite.sh" /work/submit/lavezzo/alphaS/bench-rabbit-$t "$TASK/logs/rabbit_suite_$t" 4
    echo "[$(date -Is)] rabbit $t done rc=$?"
done
