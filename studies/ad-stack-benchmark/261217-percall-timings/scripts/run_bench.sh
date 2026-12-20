#!/bin/bash
# Launch ONE per-call benchmark run of one variant, pinned (timing HARD RULE), detached, with
# its log in the task's logs/ (symlink) and a line in logs/launches.txt.
#
#   run_bench.sh --label <name> --cores <cpulist> --scetlib <tree> [--scetlib-build <dir>]
#                [--scetlib-tf <scetlib_tf.py>] [--wremnants <tree>] [--rabbit <tree>]
#                --cache <cache.npz> --card <card.hdf5> [--threads 128] [--out <dir>]
#                [--fg] [-- <extra percall_bench.py options>]
#
# Defaults: --threads 128, --wremnants = the HQ-name-bridge worktree (#808, needed for hq_* names),
# --out = the task's ceph data area. --fg runs in the foreground (debug). Everything after `--`
# goes to percall_bench.py (--reps, --pm-args, --rabbit-args, --debug, ...).
#
# The pinning is done twice: `taskset -c <cores>` around the container, and percall_bench.py
# re-asserts it (sched_setaffinity before any heavy import) and refuses a core set that overlaps
# another live harness's cores or their hyperthread siblings.
set -euo pipefail
TASK=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261217-percall-timings
IMG=${BENCH_IMAGE:-/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69}
OUTDEF=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261217_percall_timings/runs

label= cores= scetlib= sbuild= stf= wrem=/work/submit/lavezzo/alphaS/WRemnants-hq-names rabbit=
cache= card= threads=128 out=$OUTDEF fg=false
while [ $# -gt 0 ]; do
    case "$1" in
        --label) label=$2; shift 2;;
        --cores) cores=$2; shift 2;;
        --scetlib) scetlib=$2; shift 2;;
        --scetlib-build) sbuild=$2; shift 2;;
        --scetlib-tf) stf=$2; shift 2;;
        --wremnants) wrem=$2; shift 2;;
        --rabbit) rabbit=$2; shift 2;;
        --cache) cache=$2; shift 2;;
        --card) card=$2; shift 2;;
        --threads) threads=$2; shift 2;;
        --out) out=$2; shift 2;;
        --fg) fg=true; shift;;
        --) shift; break;;
        *) echo "unknown option $1" >&2; exit 2;;
    esac
done
for v in label cores scetlib cache card; do
    [ -n "${!v}" ] || { echo "--$v is required" >&2; exit 2; }
done
[ -d "$scetlib" ] || { echo "no SCETlib tree $scetlib" >&2; exit 2; }
[ -d "${sbuild:-$scetlib/build}/lib" ] || { echo "no build at ${sbuild:-$scetlib/build}/lib" >&2; exit 2; }

mkdir -p "$out" "$TASK/logs"
ts=$(date +%y%m%d_%H%M%S)
log="$out/${label}_${ts}.log"
ln -sfn "$log" "$TASK/logs/${label}_${ts}.log"

cmd=(taskset -c "$cores" singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs/ "$IMG"
     env BENCH_SCETLIB="$scetlib" BENCH_SCETLIB_BUILD="$sbuild" BENCH_SCETLIB_TF="$stf"
         BENCH_WREMNANTS="$wrem" BENCH_RABBIT="$rabbit" BENCH_THREADS="$threads"
     bash "$TASK/scripts/env_incontainer.sh"
     python3 "$TASK/scripts/percall_bench.py" --label "$label" --cores "$cores" --threads "$threads"
         --cache "$cache" --card "$card" --out "$out" "$@")
echo "$label $ts $(hostname) :: ${cmd[*]}" >> "$TASK/logs/launches.txt"
if $fg; then
    "${cmd[@]}" 2>&1 | tee "$log"
else
    setsid nohup "${cmd[@]}" > "$log" 2>&1 < /dev/null &
    echo "pid $! log $log"
fi
