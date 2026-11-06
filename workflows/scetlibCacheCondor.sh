#!/bin/bash
# Build a SCETlib autodiff cache on HTCondor (CMS global pool, from submit), one job per
# bin group, and merge it. A thin wrapper around SCETlib's
# examples/matched_ad/condor_cache_build.py (MR !25, on autodiff-sigmaul-PDF-rebase) with OUR defaults: paths, image,
# account, proxy. Recipe, numbers and pitfalls: knowledge/20_frameworks/scetlib_ad_cache_condor_build.md
#
#   scetlibCacheCondor.sh build                       # once per SCETlib checkout (in-tree DATA_DIR)
#   scetlibCacheCondor.sh submit <name> [-c runcard] [driver opts] [-- prepare_cache args]
#   scetlibCacheCondor.sh status   <name>
#   scetlibCacheCondor.sh resubmit <name>
#   scetlibCacheCondor.sh merge    <name> [--check N]  # -> <rundir>/merged/<name>.npz (+ .conf)
#
# submit/status/resubmit run on the HOST (condor_submit/condor_q are not in the container);
# build and merge enter the container themselves. Run it from a plain login shell.
#
# Environment overrides:
#   SCETLIB_CONDOR_SRC  SCETlib checkout to build/ship (default below; must be BUILT here,
#                       with scetlib_DATA_DIR inside it -- `build` does that)
#   CACHE_RUN_BASE      where run directories go (must be under /ceph/submit/data: xrdcp)
#   SING_IMAGE          container for build/merge (jobs use the image resolved at submit)
set -euo pipefail

SRC=${SCETLIB_CONDOR_SRC:-/work/submit/lavezzo/alphaS/scetlib-condor-cache-main/scetlib-cms}
RUN_BASE=${CACHE_RUN_BASE:-/ceph/submit/data/group/cms/store/user/$USER/alphaS/scetlib_caches}
IMAGE=${SING_IMAGE:-/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:latest}
WREM=${WREM_BASE:-/home/submit/lavezzo/alphaS/WRemnants}
DEFAULT_RUNCARD=$WREM/scripts/rabbit/scetlib_ad/conf/Z_CT18Z_N3p0LL_FranksVals.conf
# clad is a compile-time plugin pinned by bootstrap.sh (d93318b5); reuse the built one
CLAD=${CLAD_INSTALL:-/work/submit/lavezzo/alphaS/scetlib-ad-2da973d/clad-install}
REF_BEAMFUNC=/home/submit/lavezzo/alphaS/WRemnants/scetlib-cms/share/scetlib/beamfunc
DRIVER=$SRC/examples/matched_ad/condor_cache_build.py
BINDS=/scratch/,/work/,/home/,/ceph/,/cvmfs

usage() { sed -n '2,23p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }
in_container() {
    singularity exec --bind "$BINDS" "$IMAGE" bash -c "
        source /opt/venv/bin/activate
        export LHAPDF_DATA_PATH=/cvmfs/sft.cern.ch/lcg/external/lhapdfsets/current/:/usr/share/lhapdf/LHAPDF/
        source '$SRC/setup.sh'
        $1"
}
host_only() {
    command -v condor_submit >/dev/null || { echo "run '$1' on the submit host, not in the container" >&2; exit 1; }
}

[ $# -ge 1 ] || usage
op=$1; shift

case "$op" in
build)
    # scetlib_DATA_DIR INSIDE the checkout: the job binds its sandbox onto this path, so a
    # data dir anywhere else does not exist on a remote worker (the driver refuses it).
    # Beamfunc sets are symlinked from the reference tree (byte-identical grids; the
    # tarball dereferences them), which also stops prepare_cache regenerating ~1 GB.
    prefix=$(dirname "$SRC")
    [ -e "$prefix/clad-install" ] || ln -sfn "$CLAD" "$prefix/clad-install"
    mkdir -p "$SRC/share/scetlib/beamfunc"
    for d in "$REF_BEAMFUNC"/*_beamfunc; do
        [ -d "$d" ] && ln -sfn "$d" "$SRC/share/scetlib/beamfunc/$(basename "$d")"
    done
    singularity exec --bind "$BINDS" "$IMAGE" bash -c "
        set -e; source /opt/venv/bin/activate; cd '$SRC'
        cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
            -DCMAKE_C_COMPILER=\$(command -v clang) -DCMAKE_CXX_COMPILER=\$(command -v clang++) \
            -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -Dscetlib_enable_clad=ON \
            -DCLAD_INSTALL_DIR='$prefix/clad-install' \
            -Dscetlib_enable_doxygen=OFF -Dscetlib_enable_mathematica=OFF \
            -Dscetlib_DATA_DIR='$SRC/share/scetlib'
        ./bootstrap.sh -p '$prefix' -j ${JOBS:-64}"
    ;;
submit)
    host_only submit
    [ $# -ge 1 ] || usage
    name=$1; shift
    runcard=$DEFAULT_RUNCARD
    if [ "${1:-}" = "-c" ]; then runcard=$2; shift 2; fi
    grep -q '^\[Grid_qT\]' "$runcard" || {
        echo "$runcard has no [Grid_*] sections: the cache would have no bins" >&2; exit 1; }
    # Our production choices: --n-train 9 (what every production cache used; prepare_cache's
    # own default is 1.5 x n_params, ~n_train^2 more expensive). Anything after `--` is
    # appended, so a later --n-train wins.
    driver_opts=(); builder=(--n-train 9)
    while [ $# -gt 0 ]; do
        if [ "$1" = "--" ]; then shift; builder+=("$@"); break; fi
        driver_opts+=("$1"); shift
    done
    /usr/bin/python3 "$DRIVER" submit -c "$runcard" -d "$RUN_BASE/$name" \
        "${driver_opts[@]}" -- "${builder[@]}"
    echo "status:  $0 status $name"
    ;;
status|resubmit)
    host_only "$op"
    [ $# -ge 1 ] || usage
    /usr/bin/python3 "$DRIVER" "$op" -d "$RUN_BASE/$1"
    ;;
merge)
    [ $# -ge 1 ] || usage
    name=$1; shift
    in_container "python3 '$DRIVER' merge -d '$RUN_BASE/$name' -o '$RUN_BASE/$name/merged/$name.npz' --threads 32 $*"
    ;;
*) usage ;;
esac
