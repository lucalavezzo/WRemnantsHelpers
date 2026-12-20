#!/bin/bash
# histmaker.sh <theoryCorr nominal tag> <postfix> [extra mz_dilepton args...]
# = workflows/histmaker_unfolding.sh (the unfolding histmaker helper) with -e overriding its theoryCorr list to the AD
# recipe (Arne's / the nominal 260915_Z_histmaker_adcorr command: the FranksValsVars pdfvars/pdfas + MSHT20 mb/mc range
# sidecars, --pdfs ct18z msht20mcrange_renorm msht20mbrange_renorm, --responseGenBinning theoryCorr). argparse: the later
# --theoryCorr/--maxFiles/-j win over the helper's. Main's defaults (--muonScaleVariation onnxReweight, --cvhBadModules sf)
# are kept. Run via env.sh.
set -e
TAG=${1:?tag}; PF=${2:?postfix}; shift 2
B=scetlib_dyturbo_LatticeNPLambda4Bugfix_FranksValsVars
ls -la $WREM_BASE/wremnants-data/data/TheoryCorrections/${TAG}_CorrZ.pkl.lz4
bash $MY_WORK_DIR/workflows/histmaker_unfolding.sh -p "$PF" -e "--theoryCorr $TAG ${B}_CT18Z_N3p0LL_N2LO_pdfvars ${B}_CT18Z_N3p0LL_N2LO_pdfas ${B}_MSHT20mcrange_N3p0LL_N2LO_pdfvars ${B}_MSHT20mbrange_N3p0LL_N2LO_pdfvars --pdfs ct18z msht20mcrange_renorm msht20mbrange_renorm --responseGenBinning theoryCorr -v 3 $*"
