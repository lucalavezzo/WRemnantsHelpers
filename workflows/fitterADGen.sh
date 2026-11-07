#!/usr/bin/env bash
# Gen-level (unfolded sigma_UL) alphaS fit with the scetlib_ad param model.
# The AD counterpart of theoryFitDirect.sh (card step) with fitterAD.sh's constrained fit (fit step).

usage() {
    echo "Usage: fitterADGen.sh <unfolding_fitresult> -c <cache_dir> -g <predGenerator> -o <output_dir> [options]"
    echo "   or: fitterADGen.sh --card <sigmaUL card> -c <cache_dir> -o <output_dir> [options]"
    echo "-g, --generator <the cache-derived correction the unfolding's prior used, e.g. ..._adcorrAV; required to build a card>"
    echo "--card <existing sigmaUL card: skip the card step>"
    echo "-e, --extra-setup <extra feedRabbitSigmaUL arguments>"
    echo "-f, --extra-fit <extra rabbit_fit arguments, e.g. param-model tokens and -v 4>"
    echo "-p, --postfix <postfix>   -n, --name <card outname (default sigmaUL_ad)>   --pdf <pdf (default ct18z)>"
    echo "--asimov <Asimov instead of the unfolded data>"
    echo "--lattice <add the ASWZ lattice CS-kernel chi2 (LatticeCSTerm, LATFROZ_V3 defaults), tau=8>"
    echo "--computeSaturatedProjectionTests <also run the ptVGen/absYVGen projected-saturated tests (as rabbit_fit's flag)>"
    echo "--saturated-from <fitresults> <skip the main fit, run only the saturated tests from this fit>"
    echo ""
    echo "The fit is always the constrained one (NPDomainConstraints under trust-constr, as fitterAD.sh --constraints):"
    echo "one call for fit + Hessian + impacts + hists -> fitresults_<PF>.hdf5, and with --computeSaturatedProjectionTests"
    echo "a second, warm call for the saturated tests -> fitresults_<PF>_sat.hdf5."
    echo "-h, --help <show this help message>"
    exit 1
}

if [ -z "$1" ]; then
    usage
fi

input_file=""
if [[ "$1" != -* ]]; then
    input_file="$1"
    shift
fi

card=""
cache=""
output_dir=""
extra_setup=""
extra_fit=""
postfix=""
pred_generator=""
outname="sigmaUL_ad"
pdf="ct18z"
do_asimov=false
do_lattice=false
do_saturated=false
saturated_from=""

PARSED=$(getopt -o c:o:e:f:p:g:n:h --long cache:,output:,extra-setup:,extra-fit:,postfix:,generator:,name:,pdf:,card:,asimov,lattice,computeSaturatedProjectionTests,saturated-from:,help -- "$@")
if [[ $? -ne 0 ]]; then
    echo "Failed to parse arguments." >&2
    exit 1
fi
eval set -- "$PARSED"

while true; do
    case "$1" in
        -c|--cache)       cache="$2"; shift 2 ;;
        -o|--output)      output_dir="$2"; shift 2 ;;
        -e|--extra-setup) extra_setup="$2"; shift 2 ;;
        -f|--extra-fit)   extra_fit="$2"; shift 2 ;;
        -p|--postfix)     postfix="$2"; shift 2 ;;
        -g|--generator)   pred_generator="$2"; shift 2 ;;
        -n|--name)        outname="$2"; shift 2 ;;
        --pdf)            pdf="$2"; shift 2 ;;
        --card)           card="$2"; shift 2 ;;
        --asimov)         do_asimov=true; shift ;;
        --lattice)        do_lattice=true; shift ;;
        --computeSaturatedProjectionTests) do_saturated=true; shift ;;
        --saturated-from) saturated_from="$2"; do_saturated=true; shift 2 ;;
        -h|--help)        usage ;;
        --)               shift; break ;;
        *)                echo "Unexpected option: $1" >&2; exit 1 ;;
    esac
done

if [ -z "$WREM_BASE" ]; then
    echo "WREM_BASE is not set. Please source setup.sh first."
    exit 1
fi
if [ -z "$SCETLIB_BUILD" ]; then
    echo "SCETLIB_BUILD is not set. Please source the setup.sh in the scetlib-cms build."
    exit 1
fi
if [ -z "$cache" ]; then
    echo "Cache directory is required. Use -c to specify it."
    exit 1
fi
if [ -z "$card" ] && [ -z "$input_file" ]; then
    echo "Give either an unfolding fitresult (to build the card) or --card." >&2
    exit 1
fi
if [ -z "$output_dir" ]; then
    output_dir=$(dirname "${card:-$input_file}")
fi
mkdir -p "$output_dir"
echo "Output directory: $output_dir"

# The commands are built as strings and word-split by run_cmd, so ".*" would be glob-expanded: turn globbing off.
set -f
run_cmd() {
    echo "$1"
    if [ -t 1 ]; then
        $1 2>&1 | tee /dev/tty
        return ${PIPESTATUS[0]}
    else
        $1 2>&1
    fi
}

# ---- card -------------------------------------------------------------------------------------------------
# The prediction is the cache-anchored correction the unfolding's prior used (the model anchors there), and every
# template the AD model replaces is excluded: alpha_s (model POI), the CT18Z eigenvectors (pdfEig*), the NP
# lambdas, TNPs, transition point and muR envelope (model parameters / model scale envelope). Kept: the PDF b/c-mass
# ranges, mb_fo, pythiaew_ISR_Corr. See studies/z-data-unfolding/261009-ad-genlevel-fit.
if [ -z "$card" ]; then
    if [ -z "$pred_generator" ]; then
        echo "-g is required to build a card: the cache-derived correction the unfolding's prior used (e.g." >&2
        echo "scetlib_dyturbo_LatticeNPLambda4Bugfix_FranksValsVars_CT18Z_N3p0LL_N2LO_adcorrAV)." >&2
        exit 1
    fi
    setup_command="python ${WREM_BASE}/scripts/rabbit/feedRabbitSigmaUL.py --infile ${input_file} \
--predGenerator ${pred_generator} --pdfs ${pdf} -o ${output_dir} --systematicType log_normal \
--fitresultMapping 'Select helicitySig:0' --channelSigmaUL ch0_masked --outname ${outname} \
--excludeNuisances '^(pdfAlphaS|pdf[0-9]+CT18Z|.*scetlibNP.*|resumTNP_.*|resumTransitionZ|resumFOScaleZ)$' \
${postfix:+--postfix ${postfix}} ${extra_setup}"
    echo "Executing command: $setup_command"
    setup_output=$(eval "$setup_command 2>&1" | tee /dev/stderr)
    card=$(echo "$setup_output" | grep -oP '(?<=Write output file ).*' | sed 's/\x1B\[[0-9;]*[a-zA-Z]//g' | tail -1)
    if [ -z "$card" ] || [ ! -s "$card" ]; then
        echo "[fitterADGen] the card step wrote no card; stopping" >&2
        exit 1
    fi
fi
echo "sigmaUL card: $card"

# ---- fit --------------------------------------------------------------------------------------------------
if $do_asimov; then
    toys="-t -1"
    blind_arg=""
else
    toys="-t 0"
    # alpha_s stays BLINDED (never --unblind). The sigma_UL card is non-integral, so rabbit's auto frame would be the
    # MC one: force the data frame, so blinded gen and reco alpha_s can be subtracted.
    blind_arg="--blindingFrame data"
fi
# The gen likelihood: covariance chi2 of the unfolded sigma_UL; the card has no bin-by-bin stat.
gen_arg="--covarianceFit --noBinByBinStat --noPostfitProfileBB"
# = fitterAD.sh --constraints
constraints_arg="--constraints wremnants.postprocessing.scetlib_ad.np_damping_wall.NPDomainConstraints margin=0 \
--minimizerMethod trust-constr --earlyStopping -1 --maxRestarts 0 --minimizerGtol 1e-8 \
--minimizerXtol 1e-10 --minimizerBarrierTol 1e-9 --minimizerMaxiter 600"
lattice_arg=""
if $do_lattice; then
    lat=wremnants.postprocessing.scetlib_ad.lattice_cs_term
    lattice_arg="--regularizationStrength 8 -r ${lat}.LatticeCSTerm ${lat}.LatticeCSTermMapping"
fi
model_arg="--paramModel wremnants.postprocessing.scetlib_ad.SCETlibADParamModel \
cache=$cache/cache.npz conf=$cache/cache.conf gen_level=1"
maps_arg="-m BaseMapping -m Project chSigmaUL ptVGen -m Project chSigmaUL absYVGen"
out_file="fitresults${postfix:+_${postfix}}.hdf5"
main_file="${output_dir}/${out_file}"

# Main call: fit + Hessian + impacts + hists, no preconditioner (harmful for the cold trust-constr fit).
# --jitCompile off and --globalImpactsDisableJVP are required with this model (see fitterAD.sh).
if [ -z "$saturated_from" ]; then
    fit_command="rabbit_fit.py $card --jitCompile off -o $output_dir $toys ${postfix:+--postfix $postfix} \
$gen_arg $blind_arg $maps_arg --computeHistErrors --doImpacts --globalImpacts --globalImpactsDisableJVP --saveHists \
$lattice_arg $constraints_arg --snapshotFile ${output_dir}/snapshot_${out_file} --snapshotInterval 0.25 \
$model_arg $extra_fit"
    run_cmd "$fit_command"
    rc=$?
    if [ $rc -ne 0 ]; then exit $rc; fi
else
    main_file="$saturated_from"
fi
if ! $do_saturated; then
    exit 0
fi

# Saturated tests as their own warm call (as in fitterAD.sh): load the main fit, warm start + full spectral
# preconditioner, gtol 1e-5. Needs rabbit with #194 and #195.
rabbit_dir=$(python3 -c "import os, rabbit; print(os.path.dirname(rabbit.__file__))" 2>/dev/null)
if ! grep -qs "minimizerWarmStart" "$rabbit_dir/parsing.py" || ! grep -rqs "jac_to_internal" "$rabbit_dir"; then
    echo "[fitterADGen] the imported rabbit ($rabbit_dir) lacks the trust-constr warm start (#195) and/or" >&2
    echo "              --precondition with --constraints (#194), needed for the saturated tests." >&2
    exit 1
fi
if [ ! -s "$main_file" ]; then
    echo "[fitterADGen] no main fit result at $main_file; not running the saturated tests" >&2
    exit 1
fi
pf_sat="${postfix:+${postfix}_}sat"
sat_command="rabbit_fit.py $card --jitCompile off -o $output_dir $toys --postfix $pf_sat \
$gen_arg $blind_arg --precondition --preconditionParams .* --preconditionBlocks none --preconditionTransform spectral \
$maps_arg --computeSaturatedProjectionTests --computeHistErrors --saveHists \
$lattice_arg $constraints_arg --minimizerWarmStart auto --minimizerGtol 1e-5 \
--snapshotFile ${output_dir}/snapshot_fitresults_${pf_sat}.hdf5 --snapshotInterval 0.25 \
$model_arg $extra_fit --externalPostfit $main_file --noFit"
echo "[fitterADGen] saturated tests from $main_file -> ${output_dir}/fitresults_${pf_sat}.hdf5"
run_cmd "$sat_command"
