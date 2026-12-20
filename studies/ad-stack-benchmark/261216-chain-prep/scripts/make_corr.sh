#!/bin/bash
# make_corr.sh <cache_dir> <outdir> <nominal-name> [threads]
# cache_to_theorycorr.py on <cache_dir>/cache.{npz,conf}: the adcorr recipe verbatim (as n4ll-nnlo-fit/261112-theory-corr
# make_corrections.sh: --minnlo Arne's finePtAbsY gen hist, --minnloStyle production, --minnloh nominal_gen).
# Writes to <outdir> (NOT into wremnants-data: the converter also writes cache_to_theorycorr_mapping.json there, and in
# our overlay that file is a symlink to the main checkout's), then links the pkl into the worktree's data overlay.
# Run via env.sh (container, worktree WRemnants-hq-names + #808, SCETlib s24 build).
set -e
C=${1:?cache_dir}; OUT=${2:?outdir}; NAME=${3:?nominal-name}; THR=${4:-16}
MINNLO=/scratch/submit/cms/areimers/wmass/gendistributions/w_z_gen_dists_maxFiles_m1_finePtAbsY.hdf5
DEST=$WREM_BASE/wremnants-data/data/TheoryCorrections
mkdir -p $OUT
[ -e $DEST/${NAME}_CorrZ.pkl.lz4 ] && { echo "refusing: $DEST/${NAME}_CorrZ.pkl.lz4 exists"; exit 1; }
/usr/bin/time -v python3 scripts/corrections/cache_to_theorycorr.py --cache $C/cache.npz --conf $C/cache.conf \
  --minnlo $MINNLO --minnloStyle production --minnloh nominal_gen --nominal-name $NAME -o $OUT --threads $THR
ln -s $OUT/${NAME}_CorrZ.pkl.lz4 $DEST/${NAME}_CorrZ.pkl.lz4
ls -la $DEST/${NAME}_CorrZ.pkl.lz4
