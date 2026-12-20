#!/bin/bash
# Run the fit with the scetlib_ad param model for the alphaS analysis
#
# Since 2026-12-20 the --constraints main fit runs in TWO LEGS by default (Luca's decision): leg 1 cold trust-constr
# capped at --leg1-maxiter (exact, 40 it; or Gauss-Newton with --gauss-newton, 200 it), minimisation only; leg 2 warm
# exact trust-constr from leg 1's end point with full-scope spectral preconditioning, then the post-fit. --single-leg
# restores the old single cold call. See --help and studies/ad-stack-benchmark/261220-fitterad-two-leg.

usage() {
    echo "Usage: fitterAD.sh <card> -c <cache_dir> -o <output_dir>"
    echo "-f <extra arguments for rabbit_fit.py> -p <postfix>"
    echo "--asimov <Asimov instead of real data>"
    echo "--wall <add the NP damping wall (C^2 ramp by default), tau=8>"
    echo "--tau-continuation <with --wall: run a tau=5 stage first, then tau=8 warm from it (opt-in)>"
    echo "--constraints <physical NP region as HARD constraints (NPDomainConstraints) under trust-constr; no wall; main fit in two legs by default (below)>"
    echo "--lattice <add the ASWZ lattice CS-kernel chi2 (LatticeCSTerm, LATFROZ_V3 defaults), tau=8>"
    echo "--computeSaturatedProjectionTests <also run the ptll projected-saturated test (as rabbit_fit's flag)>"
    echo "--saturated-from <fitresults> <with --constraints: skip the main fit, run only the saturated test from this fit>"
    echo "--gauss-newton <with --constraints: leg 1 is cold Gauss-Newton (--minimizerParamModelCurvature approximate: SCETlib's"
    echo "    second derivatives off while iterating, exact gradient) instead of cold exact; default --leg1-maxiter 200."
    echo "    Needs a rabbit with --minimizerParamModelCurvature (rabbit #244/#251/#250 + WRemnants #806).>"
    echo "--leg1-maxiter <N> <with --constraints: iteration cap of leg 1 (default 40 exact, 200 with --gauss-newton)>"
    echo "--single-leg <with --constraints: the pre-2026-12-20 behaviour, ONE cold exact call (fit + post-fit, no"
    echo "    preconditioner): reproduces old commands. Not with --gauss-newton.>"
    echo "--dry-run <print the rabbit_fit.py commands and run nothing>"
    echo ""
    echo "Canonical nominal fit: fitterAD.sh <card> -c <cache> -o <out> -p <PF> --constraints [--lattice] [--gauss-newton] \\"
    echo "    [--computeSaturatedProjectionTests] -f '<param-model tokens> -v 4'"
    echo "With --constraints the main fit runs in TWO LEGS by default (2026-12-20, studies/ad-stack-benchmark/261220-fitterad-two-leg):"
    echo "  leg 1: cold trust-constr (exact, or Gauss-Newton with --gauss-newton), minimisation only, capped at --leg1-maxiter"
    echo "         -> fitresults_<PF>_leg1.hdf5 (_gn with --gauss-newton) + its snapshot;"
    echo "  leg 2: warm exact trust-constr from leg 1's end point (full vector, its snapshot) with full-scope spectral"
    echo "         preconditioning, gtol 1e-6, then the normal post-fit (Hessian, impacts, hists) -> fitresults_<PF>.hdf5."
    echo "  If an exact leg 1 already converged (scipy status gtol/xtol), leg 2 is only the post-fit at that point (--noFit);"
    echo "  a converged Gauss-Newton leg 1 still gets the exact leg 2 (it exits quickly at a minimum)."
    echo "  Measured on the HQ s24 card (MPH stack), whole fitterAD call incl. post-fit, no saturated step: default 0.72M CPU-s"
    echo "  (1.6 h), --gauss-newton 0.47M (1.1 h), vs 1.81M (4.0 h) for the old single call; same minimum and post-fit"
    echo "  (studies/ad-stack-benchmark/261220-fitterad-two-leg, 261219-recipe-retime)."
    echo "--computeSaturatedProjectionTests adds a further call that loads fitresults_<PF>.hdf5 and runs only the ptll"
    echo "saturated test (warm start, spectral preconditioner, gtol 1e-5) -> fitresults_<PF>_sat.hdf5."
    echo "Gauss-Newton can end in a different local minimum than the exact fit (4 of 12 runs in studies/ad-fit-speed);"
    echo "leg 2 is exact, so it ends at a true minimum, but compare losses across starts."
    echo "-h, --help <show this help message>"
    exit 1
}

if [ -z "$1" ]; then
    usage
fi

card=$1
shift

do_asimov=false
do_wall=false
do_tau_continuation=false
do_constraints=false
do_lattice=false
do_saturated=false
do_gauss_newton=false
do_single_leg=false
do_dry_run=false
leg1_maxiter=""
saturated_from=""

PARSED=$(getopt -o c:o:f:p:h --long cache:,output:,extra-fit:,postfix:,asimov,wall,tau-continuation,no-tau-continuation,constraints,lattice,computeSaturatedProjectionTests,saturated-from:,gauss-newton,leg1-maxiter:,single-leg,dry-run,help -- "$@")
if [[ $? -ne 0 ]]; then
    echo "Failed to parse arguments." >&2
    exit 1
fi
eval set -- "$PARSED"

while true; do
    case "$1" in
        -c|--cache)      cache="$2"; shift 2 ;;
        -o|--output)     output_dir="$2"; shift 2 ;;
        -f|--extra-fit)  extra_fit="$2"; shift 2 ;;
        -p|--postfix)    postfix="$2"; shift 2 ;;
        --asimov)        do_asimov=true; shift ;;
        --wall)          do_wall=true; shift ;;
        --tau-continuation) do_tau_continuation=true; shift ;;
        --no-tau-continuation) do_tau_continuation=false; shift ;;  # the default since 2026-10-08, kept for old commands
        --constraints)   do_constraints=true; shift ;;
        --lattice)       do_lattice=true; shift ;;
        --computeSaturatedProjectionTests) do_saturated=true; shift ;;
        --saturated-from) saturated_from="$2"; do_saturated=true; shift 2 ;;
        --gauss-newton)  do_gauss_newton=true; shift ;;
        --leg1-maxiter)  leg1_maxiter="$2"; shift 2 ;;
        --single-leg)    do_single_leg=true; shift ;;
        --dry-run)       do_dry_run=true; shift ;;
        -h|--help)       usage ;;
        --)              shift; break ;;
        *)               echo "Unexpected option: $1" >&2; exit 1 ;;
    esac
done

if $do_constraints && $do_wall; then
    echo "--constraints and --wall are alternatives (hard constraints vs the penalty); pick one." >&2
    exit 1
fi

if [ -n "$saturated_from" ] && ! $do_constraints; then
    echo "--saturated-from needs --constraints (it is the separate saturated-test call of the constrained fit)." >&2
    exit 1
fi

if $do_gauss_newton && ! $do_constraints; then
    echo "--gauss-newton needs --constraints (it is leg 1 of the two-leg constrained fit)." >&2
    exit 1
fi

if $do_gauss_newton && $do_single_leg; then
    echo "--gauss-newton and --single-leg: a Gauss-Newton minimisation alone does not reach the minimum with hard" >&2
    echo "constraints (its post-fit then fails: face_held_covariance ... not positive definite); it needs the exact leg 2." >&2
    exit 1
fi

if [ -n "$leg1_maxiter" ] && { ! $do_constraints || $do_single_leg; }; then
    echo "--leg1-maxiter applies to the two-leg constrained fit only (--constraints, without --single-leg)." >&2
    exit 1
fi
if [ -n "$leg1_maxiter" ] && ! [[ "$leg1_maxiter" =~ ^[1-9][0-9]*$ ]]; then
    echo "--leg1-maxiter takes a positive integer, got '$leg1_maxiter'." >&2
    exit 1
fi

if $do_gauss_newton && [ -n "$saturated_from" ]; then
    echo "--gauss-newton and --saturated-from: --saturated-from skips the main fit, so there is nothing to minimise." >&2
    exit 1
fi

if [ -z "$cache" ]; then
    echo "Cache directory is required. Use -c to specify it."
    exit 1
fi

# check if WREM_BASE is set (not needed to print the commands)
if [ -z "$WREM_BASE" ] && ! $do_dry_run; then
    echo "WREM_BASE is not set. Please source the setup.sh in WRemnants."
    exit 1
fi
# the param model needs the SCETlib autodiff build
if [ -z "$SCETLIB_BUILD" ] && ! $do_dry_run; then
    echo "SCETLIB_BUILD is not set. Please source the setup.sh in the scetlib-cms build."
    exit 1
fi

if [ -z "$output_dir" ]; then
    output_dir=$(dirname "$card")
fi
if [ ! -d "$output_dir" ] && ! $do_dry_run; then
    mkdir -p "$output_dir"
fi
echo "Output directory: $output_dir"

if $do_asimov; then
    toys="-t -1"
else
    toys="-t 0"
fi

wall_arg=""
wall_reg=""
if $do_wall; then
    wall=wremnants.postprocessing.scetlib_ad.np_damping_wall
    wall_reg="-r ${wall}.NPDampingWall ${wall}.NPDampingMapping margin=0"
    wall_arg="--regularizationStrength 8 $wall_reg"
fi

# Hard constraints (2026-10-15): the wall's own conditions as trust-constr inequality rows, so the
# physical NP region is enforced exactly with no penalty in the loss. Converges from the cold anchor
# (studies/trust-constr-nominal/261013-constraints-class-validation, V2: 104 it / 2.3 h). The
# tolerances are V2's; --earlyStopping -1 because <20 silently aborts trust-constr
# (knowledge/20_frameworks/rabbit_minimizer_tolerances.md). At an active face rabbit stores the
# face-held covariance and SKIPS --doImpacts (global impacts still run).
# gtol 1e-6 (was 1e-8, 2026-11-16): replayed on 4 cold CT18Z fits it leaves <= 2.7e-6 of loss, so no
# parameter moves > 0.003 sigma after the stop, saving 13-34 % of the minimisation. NOT looser: at 1e-5
# the weakest active face can fall outside rabbit's active_tol (studies/n4ll-nnlo-fit/261115-tolerance).
constraints_arg=""
if $do_constraints; then
    constraints_arg="--constraints wremnants.postprocessing.scetlib_ad.np_damping_wall.NPDomainConstraints margin=0 \
--minimizerMethod trust-constr --earlyStopping -1 --maxRestarts 0 --minimizerGtol 1e-6 \
--minimizerXtol 1e-10 --minimizerBarrierTol 1e-9 --minimizerMaxiter 600"
fi

# ASWZ lattice CS-kernel chi2 in the likelihood (LatticeCSTerm; its defaults ARE LATFROZ_V3) at tau=8.
# The CS lambdas are prior-free by default (WRemnants cc3859f4), so this term is their only external
# constraint. See studies/lattice-cs-kernel.
lattice_arg=""
if $do_lattice; then
    lat=wremnants.postprocessing.scetlib_ad.lattice_cs_term
    lattice_arg="-r ${lat}.LatticeCSTerm ${lat}.LatticeCSTermMapping"
    [ -z "$wall_arg" ] && lattice_arg="--regularizationStrength 8 $lattice_arg"
fi

postfix_arg=""
if [ -n "$postfix" ]; then
    postfix_arg="--postfix ${postfix}"
fi

# --jitCompile off is mandatory: the param model calls SCETlib through a
# tf.py_function, which XLA cannot lower.
# --globalImpactsDisableJVP is REQUIRED with this model, not optional: the JVP
# route uses tf.autodiff.ForwardAccumulator, which silently returns a ZERO
# tangent through the tf.py_function this model calls SCETlib with. That drops
# the ParamModel leg of dbeta/dx and makes the binByBinStat global impact
# garbage (measured 8x the total sigma, and a negative var_nobs saved as NaN).
# See studies/scetlib-ad-param-model/260914-global-impacts.
# --snapshotFile is NOT optional: rabbit's SIGTERM handler is a no-op without a
# filename (rabbit/snapshot.py), so a fit killed without one loses everything --
# and these fits run for hours.
# Named after the OUTPUT file rabbit will write, so the pair is obvious and two
# fits can never share a snapshot: rabbit's --outname defaults to
# fitresults.hdf5 and it inserts the postfix, giving fitresults_<postfix>.hdf5.
out_file="fitresults${postfix:+_${postfix}}.hdf5"
snapshot_arg="--snapshotFile ${output_dir}/snapshot_${out_file} --snapshotInterval 0.25"

# Full-scope spectral preconditioning (2026-10-09): the projected-saturated sub-fit is ill-conditioned
# (kappa ~1e9-1e10, alphaS nearly degenerate with the 39 per-bin scales); with this it needs 614 instead of
# 2150 Hessian-vector products (~3x faster, same minimum). The flag is fitter-wide, so the main fit also
# pays one Hessian (~5-15 min) to build its preconditioner. Accepted (Luca); no rabbit change for now.
# See studies/constrained-fit-strategy/261008-saturated-subfit-diagnosis.
precond_arg="--precondition --preconditionParams .* --preconditionBlocks none --preconditionTransform spectral"
# The commands are built as strings and word-split by run_cmd, so ".*" would be glob-expanded against the cwd
# (".git", "..", ...): turn globbing off. Nothing in this script relies on it.
set -f

saturated_arg=""
$do_saturated && saturated_arg="--computeSaturatedProjectionTests"
postfit_args="-m Project ch0 ptll $saturated_arg --computeHistErrors \
--doImpacts --globalImpacts --globalImpactsDisableJVP --saveHists"
model_arg="--paramModel wremnants.postprocessing.scetlib_ad.SCETlibADParamModel \
cache=$cache/cache.npz conf=$cache/cache.conf"

# Main call: fit + post-fit (Hessian, impacts, hists). The --wall (trust-krylov) path keeps the preconditioner
# and, if asked, the saturated test in this same call. Under --constraints the saturated test moves to its own call
# (below) and the preconditioner leaves the COLD fit (harmful there: PCLAT ran ~70x behind LAT); by default this
# command then becomes leg 2 of the two-leg fit and gets the preconditioner back for its WARM start (block below).
main_precond="$precond_arg"; main_postfit="$postfit_args"
if $do_constraints; then
    main_precond=""
    main_postfit="-m Project ch0 ptll --computeHistErrors --doImpacts --globalImpacts --globalImpactsDisableJVP --saveHists"
fi
fit_command="rabbit_fit.py $card --jitCompile off -o $output_dir $toys $postfix_arg \
$main_precond $main_postfit $wall_arg $lattice_arg $constraints_arg $snapshot_arg \
$model_arg $extra_fit"

run_cmd() {
    echo "$1"
    if $do_dry_run; then return 0; fi
    if [ -t 1 ]; then
        $1 2>&1 | tee /dev/tty
        return ${PIPESTATUS[0]}
    else
        $1 2>&1
    fi
}

# tau-continuation (OPT-IN since 2026-10-08, --tau-continuation). The wall is now C^2 by
# default (np_damping_wall smooth=c2), which removes the crawl this stage was added for
# (studies/constrained-fit-strategy/261008-c2-wall-test), so it only costs a cache load.
# History: started far from the minimum, trust-krylov with the relu^2 wall
# can lock in at a stiff (tau=8) relu^2 face: the step zig-zags across the face and
# scipy's radius rule freezes the trust radius at ~1/k, so the fit crawls for hours
# (CENS03, CMR1A). A tau=5 stage gets to the face region without locking in; the
# tau=8 stage then starts on the face and only removes the ~1e-4 overshoot, so the
# result IS the tau=8 answer. Costs one extra cache load.
# See studies/constrained-fit-strategy/261006-diagnosis.
if $do_wall && $do_tau_continuation; then
    pf1="${postfix:+${postfix}_}tau5"
    stage1_file="${output_dir}/fitresults_${pf1}.hdf5"
    stage1_command="rabbit_fit.py $card --jitCompile off -o $output_dir $toys \
--postfix $pf1 --noHessian --noEDM --regularizationStrength 5 $wall_reg \
--snapshotFile ${output_dir}/snapshot_fitresults_${pf1}.hdf5 --snapshotInterval 0.25 \
--paramModel wremnants.postprocessing.scetlib_ad.SCETlibADParamModel \
cache=$cache/cache.npz conf=$cache/cache.conf $extra_fit"
    echo "[fitterAD] tau-continuation, stage 1 of 2: tau=5"
    run_cmd "$stage1_command"
    rc=$?
    if [ $rc -ne 0 ] || [ ! -s "$stage1_file" ]; then
        echo "[fitterAD] stage 1 (tau=5) failed (exit $rc, output $stage1_file); not running stage 2" >&2
        exit 1
    fi
    # appended last, so it overrides any --externalPostfit given in -f (argparse: last wins)
    fit_command="$fit_command --externalPostfit $stage1_file"
    echo "[fitterAD] tau-continuation, stage 2 of 2: tau=8, warm from $stage1_file"
fi

# Rabbit features the warm, preconditioned legs need: the trust-constr warm start (#195) and --precondition
# under --constraints (#194). Used by leg 2 of the two-leg main fit and by the saturated test.
rabbit_has_warm_precond() {
    $do_dry_run && return 0
    local rabbit_dir
    rabbit_dir=$(python3 -c "import os, rabbit; print(os.path.dirname(rabbit.__file__))" 2>/dev/null)
    if ! grep -qs "minimizerWarmStart" "$rabbit_dir/parsing.py" || ! grep -rqs "jac_to_internal" "$rabbit_dir"; then
        echo "[fitterAD] the imported rabbit ($rabbit_dir) lacks the trust-constr warm start (#195) and/or" >&2
        echo "           --precondition with --constraints (#194), needed for $1. Use a rabbit with both." >&2
        return 1
    fi
    if $do_gauss_newton && ! grep -qs "minimizerParamModelCurvature" "$rabbit_dir/parsing.py"; then
        echo "[fitterAD] --gauss-newton: the imported rabbit ($rabbit_dir) has no --minimizerParamModelCurvature" >&2
        echo "           (rabbit #244/#251/#250 + WRemnants #806). Use a rabbit with it." >&2
        return 1
    fi
}

# Two-leg main fit (DEFAULT under --constraints since 2026-12-20, Luca; --single-leg restores the old single call).
# Evidence: studies/ad-stack-benchmark/261219-recipe-retime (HARD-RULE timings on the HQ s24 card, MPH stack):
# one cold exact call (E1) 1.757M CPU-s; exact 40 it -> preconditioned exact leg (X40) 0.624M (2.8x, the
# preconditioner's share); Gauss-Newton 150-200 it -> the same leg (R150/R200) 0.340-0.366M (another 1.8x);
# every recipe reached E1's minimum to <= 7.6e-6 sigma. The full-scope spectral preconditioner is harmful from a
# COLD start (PCLAT ~70x behind LAT), so leg 1 runs without it and leg 2 whitens with the exact Hessian at leg 1's
# end point (|H| = Q|Lambda|Q^T, so an indefinite Hessian there is fine: 261219-gn-precond).
#   leg 1: cold trust-constr, minimisation only (--noHessian --noEDM), capped at --leg1-maxiter (40 exact; 200 with
#          --gauss-newton, i.e. --minimizerParamModelCurvature approximate: SCETlib's second derivatives off while
#          iterating, exact gradient). GN alone never converges with the hard constraints (barrier plateau), and
#          below ~150 GN iterations the hand-off comes before the TMD valley and leg 2 crawls (R100).
#   leg 2: the main command (post-fit included) + the preconditioner, warm (--minimizerWarmStart auto) from leg 1's
#          end point. That is leg 1's snapshot: the full parameter vector, written "(converged)" whatever the stop.
# If an EXACT leg 1 already converged (scipy status 1 gtol / 2 xtol, from the stored minimizer_status), leg 2 is the
# post-fit only (--noFit at that point) and no preconditioner Hessian is paid. A converged GN leg still gets leg 2:
# only the exact curvature can tell its stationary point is a minimum.
# The leg-1 flags are appended after -f, so they override -f (argparse: last wins).
if $do_constraints && ! $do_single_leg && [ -z "$saturated_from" ]; then
    if $do_gauss_newton; then
        pf_l1="${postfix:+${postfix}_}gn"; l1_kind="Gauss-Newton"; l1_curv="--minimizerParamModelCurvature approximate"
        [ -z "$leg1_maxiter" ] && leg1_maxiter=200
    else
        pf_l1="${postfix:+${postfix}_}leg1"; l1_kind="exact"; l1_curv=""
        [ -z "$leg1_maxiter" ] && leg1_maxiter=40
    fi
    rabbit_has_warm_precond "leg 2 of the two-leg main fit" || exit 1
    l1_file="${output_dir}/fitresults_${pf_l1}.hdf5"
    l1_snap="${output_dir}/snapshot_fitresults_${pf_l1}.hdf5"
    l1_command="rabbit_fit.py $card --jitCompile off -o $output_dir $toys --postfix $pf_l1 \
$lattice_arg $constraints_arg --snapshotFile $l1_snap --snapshotInterval 0.25 \
$model_arg $extra_fit --noHessian --noEDM --minimizerMaxiter $leg1_maxiter $l1_curv"
    echo "[fitterAD] two-leg main fit, leg 1 of 2: cold $l1_kind trust-constr, <= $leg1_maxiter iterations -> $l1_file"
    run_cmd "$l1_command"
    rc=$?
    if ! $do_dry_run && { [ $rc -ne 0 ] || [ ! -s "$l1_file" ] || [ ! -s "$l1_snap" ]; }; then
        echo "[fitterAD] leg 1 failed (exit $rc, output $l1_file, snapshot $l1_snap); not running leg 2" >&2
        exit 1
    fi
    l1_status=""
    if ! $do_dry_run; then
        # "<scipy status> <message>" of leg 1; empty if unreadable (then leg 2 runs, which is always safe)
        l1_status=$(python3 -c "
import sys
from rabbit import io_tools
s = io_tools.get_fitresult(sys.argv[1]).get('minimizer_status') or {}
print(s.get('status', ''), s.get('nit', ''), s.get('message', ''))
" "$l1_file" 2>/dev/null)
        echo "[fitterAD] leg 1 ended: status/nit/message = ${l1_status:-<unreadable>}"
    fi
    l1_code=${l1_status%% *}
    if ! $do_gauss_newton && { [ "$l1_code" = 1 ] || [ "$l1_code" = 2 ]; }; then
        # appended last, so they override any --externalPostfit given in -f (argparse: last wins)
        fit_command="$fit_command --externalPostfit $l1_snap --noFit"
        echo "[fitterAD] leg 1 converged: leg 2 of 2 is the post-fit only, at $l1_snap"
    else
        fit_command="$fit_command $precond_arg --minimizerWarmStart auto --externalPostfit $l1_snap"
        echo "[fitterAD] two-leg main fit, leg 2 of 2: warm exact trust-constr + spectral preconditioner from $l1_snap," \
             "then the post-fit"
        $do_dry_run && ! $do_gauss_newton && echo "[fitterAD] (dry run: if an exact leg 1 converges, leg 2 is instead" \
             "the main command + --externalPostfit $l1_snap --noFit)"
    fi
fi

main_file="${output_dir}/${out_file}"
if [ -z "$saturated_from" ]; then
    run_cmd "$fit_command"
    rc=$?
    if [ $rc -ne 0 ]; then exit $rc; fi
else
    main_file="$saturated_from"
fi
if ! $do_constraints || ! $do_saturated; then
    exit 0
fi

# --constraints --computeSaturatedProjectionTests: the ptll saturated test as its own call (2026-10-20,
# studies/ct18z-nominal-fits). It loads the main fit (incl. its face-held covariance, so no Hessian is recomputed)
# and runs only the saturated sub-fit, which starts at the main minimum: rabbit's warm start (#195) + the full
# spectral preconditioner (#194) make it 4.75x cheaper and properly converged. gtol 1e-5: on a warm leg the
# barrier already starts below barrier_tol and optimality floors at ~1e-6, so 1e-8 only buys an xtol tail
# (dloss <= 3e-8 measured). The ptll hists are re-saved so the saturated chi2 sits next to them (plotPtll.sh).
rabbit_has_warm_precond "the saturated test" || exit 1
if [ ! -s "$main_file" ] && ! $do_dry_run; then
    echo "[fitterAD] no main fit result at $main_file; not running the saturated test" >&2
    exit 1
fi
pf_sat="${postfix:+${postfix}_}sat"
# --externalPostfit/--noFit come last so they override anything in -f (argparse: last wins).
sat_command="rabbit_fit.py $card --jitCompile off -o $output_dir $toys --postfix $pf_sat \
$precond_arg -m Project ch0 ptll --computeSaturatedProjectionTests --computeHistErrors --saveHists \
$lattice_arg $constraints_arg --minimizerWarmStart auto --minimizerGtol 1e-5 \
--snapshotFile ${output_dir}/snapshot_fitresults_${pf_sat}.hdf5 --snapshotInterval 0.25 \
$model_arg $extra_fit --externalPostfit $main_file --noFit"
echo "[fitterAD] saturated ptll test from $main_file -> ${output_dir}/fitresults_${pf_sat}.hdf5"
run_cmd "$sat_command"
