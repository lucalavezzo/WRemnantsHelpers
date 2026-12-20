---
title: L5 chain prep (histmaker, massive correction, card, fit commands)
slug: 261216-chain-prep
study: ad-stack-benchmark
status: done          # active | done | paused | abandoned
created: 2026-12-16
updated: 2026-12-16
owner: study-worker
---

# L5 chain prep: histmaker, massive correction, card, fit commands

**Task:** What are the exact, tested commands (histmaker → massive theory correction from the AD cache central → setupRabbit card → baseline fit) for the ad-stack-benchmark baseline, ready to run when cache `hq_btqt_s24_261215` is merged, and do `hq_blend`/`hq_blend_c` pass `_check_no_inert_params`? (Ledger L5 prep)

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---


## START HERE (status as of 2026-12-16)

- **Answer:** the chain is ready and tested end to end on partial caches (759-bin and two 69/70-bin merges of the
  existing shards): correction → histmaker → card → param model + softplus constraints + lattice + prefit all run on
  WRemnants main + #808. #808 open point 4 is closed: `hq_blend`/`hq_blend_c` are not inert (7.3e-5 / 2.3e-6 of max|J|
  vs the 1e-12 threshold) and the model build passes. One environment blocker found and worked around: v69 `--lattice`
  segfaults unless XRootD is imported before TF (`scripts/xrootd_first/`, on in `scripts/env.sh`). Commands: Result §4.
- **Next action:** none for this task. At 231/231: merge, then Result §4 steps 1-4 (orchestrator, L5).
- **Blocking on:** nothing (the cache).
- **Running:** nothing.

---

## Log

### 2026-12-16
- 07:20 Read study LOGBOOK (Ledger L5, Decisions), `261215-repro-gap` §3, `261215-hq-name-bridge`, `261215-cache-build`
  Result, `knowledge/20_frameworks/nominal_workflow.md`, `workflows/fitterAD.sh`, and the n4ll-nnlo-fit chain
  (`261112-theory-corr/scripts/{make_corrections,run_histmaker,make_card}.sh`, `261112-fits/scripts/run_fit.sh`).
  Coordinator (Luca): use the existing helpers, report only the gaps.
- Environment: `scripts/env.sh` = v69 image (4d33086f), worktree `WRemnants-hq-names` (12f56654 = main cccade8b + #808,
  rabbit fdb007ca), SCETlib `scetlib-s24-cache/build` (25579f9e) read-only, OpenBLAS/OMP/TF threads capped at 16.
- 07:39 **Test cache** (`scripts/merge_testcache.py`, `logs/merge_testcache.log`): the 10 missing production shards are
  all qT [0, 0.5] bins (|Y| rows 1-10), so every shard with qT >= 0.5 (220 of the 221 present; job0000 dropped) merges
  into a rectangular 11 |Y| x 69 qT = **759-bin** cache, 527.9 MB, 60 members, 70 s, with the production runcard minus
  qT [0, 0.5] as its conf. `/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261216_chain_prep/testcache/`.
  65 names; all 12 `hq_*` map to identity rabbit names through #808.
- 07:40-07:53 **Raw cache Jacobian at the anchor** (`scripts/jac_at_anchor.py`, `logs/jac_at_anchor.log`,
  `jac_at_anchor_testcache.json`): `hq_blend` nonzero in 165 bins (qT 2-10 = its window qT [2.375, 9.5]),
  max|J_col|/max|J| = 7.3e-5; `hq_blend_c` nonzero in 55 bins (qT 0.5-3, window [0.7, 2.8]), 2.3e-6. Threshold of
  `_check_no_inert_params` is 1e-12. Only `tnp_b_qqDS` is exactly zero (already in `DEFAULT_FROZEN`). Cost of one
  value+Jacobian on 759 bins at 16 threads: 712 s wall, 10 878 CPU-s, **peak RSS 193 GB**.
- 07:54 test correction launched (`scripts/make_corr.sh`, name `..._adcorrHQS24test`, `logs/make_corr_test.log`).
  wremnants-data: the worktree had none; `wremnants-data/data` -> overlay
  `/ceph/.../261216_chain_prep/wremnants-data/data` (symlinks to the main checkout's data, `TheoryCorrections/` a real
  dir of per-file symlinks), so new corrections never touch the shared data dir. `git status` of the worktree stays clean.
- 08:00-08:37 **Histmaker helper test** with the existing adcorrAV correction (`scripts/histmaker.sh` =
  `workflows/histmaker_unfolding.sh -p <PF> -e "--theoryCorr <AD list> --pdfs ... --responseGenBinning theoryCorr ..."`;
  `logs/histmaker_test_adcorrAV.log`): `--maxFiles=1 -j 16`, 26 files / 2.67 M events, exit 0. 34.5 min wall (graph
  build ~27 min, event loop 5.8 min), 2565 CPU-s, peak RSS 147 GB. Output
  `/ceph/.../alphaS/261216_histmaker_dilepton_unfolding/mz_dilepton_chainprepAVmaxF1.hdf5` (2.2 GB; `--forceDefaultName`
  from the helper gives `mz_dilepton_<postfix>.hdf5`). Note: a first detached launch died silently at start and a
  `timeout`-killed foreground debug run left an orphan histmaker writing the same file; I killed my orphan (PIDs
  3051599 tree) before it wrote.
- 08:40 **Card test** (`scripts/card.sh`, Arne's setupRabbit argv verbatim; `logs/card_test_adcorrAV.log`): exit 0,
  4.7 min, 21.5 GB RSS, `/ceph/.../261216_chain_prep/card_test_adcorrAV/ZMassDilepton_ptll_yll_adexclpdf/ZMassDilepton.hdf5`.
  `workflows/fitter.sh` cannot make this card: its setup stage passes `--pdfUncFromCorr`, which main's setupRabbit
  rejects ("unrecognized arguments", checked).
- 08:52 The 759-bin test correction runs at ~3-4.5 min per point at 16 threads (13/40 points after 58 min; the scale
  points are slowest). To finish the chain test sooner: a **row cache** (|Y| [0, 0.15], all 70 qT bins incl. qT [0, 0.5],
  21 shards, 47 MB; `scripts/merge_rowcache.py`) and its correction `..._adcorrHQS24row` (`logs/make_corr_row.log`).
- 09:13 **Row correction DONE** (`logs/make_corr_row.log`): `cache_to_theorycorr.py` accepts the 65-name HQ cache
  (no KeyError on any `hq_*`), 40 vars (central + FranksValsVars NP/scale/transition/TNP points + λ4_ν ±0.5), all
  finite. 70 bins: 20.5 min wall, 17 708 CPU-s (253 CPU-s/bin), 19.5 GB RSS. Recorded config: `np_model =
  tanh_2_softplus`, `softplus_s = 0.02`, `bT_qT`, blend + mum nuisances on, `qed_isr = off`, FranksVals anchor
  (`scripts/check_corr.py`). Central factor (cache/MiNNLO) 0.735-1.063 in |Y| [0, 0.15].
- 09:20 Massive (this cache) / massless (production adcorrAV, same FranksVals anchor, same MiNNLO denominator), |Y|
  [0, 0.15]: 0.956 at qT [0, 0.5], 1.0 at qT ~5, peak +1.35 % at qT 8-8.5, back to 0.999 above 20 GeV
  (`ratio_vs_adcorrAV_row0.txt`, `scripts/ratio_vs_adcorrAV.py`).
- 09:23 Histmaker on the row correction REFUSED, by design (`logs/histmaker_test_HQrow.log`): with
  `--responseGenBinning theoryCorr` mz_dilepton.py requires the |Y| acceptance edge 2.5 to be an absY edge of
  theoryCorr[0]. qT may start anywhere (the full qT range is kept). So the histmaker/card/model test needs an
  all-|Y| or last-row correction.
- 10:05-10:28 Second small cache **row10** (|Y| [2, 2.5], qT >= 0.5, 69 bins, 20 shards; `scripts/merge_row10cache.py`):
  its absY grid ends at 2.5, so the histmaker accepts it. Correction `..._adcorrHQS24row10`: 24 min, 20 255 CPU-s,
  22.8 GB RSS (`logs/make_corr_row10.log`).
- 10:31-11:05 **Histmaker on the HQ correction** (row10; `logs/histmaker_test_HQrow10.log`): exit 0, 34.1 min,
  136 GB RSS. `.../261216_histmaker_dilepton_unfolding/mz_dilepton_chainprepHQrow10maxF1.hdf5`.
- 11:13 **Card on it** (`logs/card_test_HQrow10.log`): exit 0, 3.5 min. The corr-based PDF/α_s sidecars pair by name
  ("Using alphaS variation ..._FranksValsVars_CT18Z_N3p0LL_N2LO_pdfas_CorrByHelicity", then excluded), i.e. naming the
  correction `<FranksValsVars sidecar stem>_adcorrHQS24` makes Arne's setupRabbit argv work verbatim. The 3 tensorwriter
  RuntimeWarnings (log/divide by zero) appear identically in the adcorrAV card: a 1-file statistics artefact.
- 11:14 The **759-bin test correction finished** (`logs/make_corr_test.log`): 3 h 20 min wall at 16 threads on a node at
  load 900-1000 (of 768 threads), 184 266 CPU-s (51 core-h), 194 GB RSS.
- 11:15-11:20 **Model test on the row10 card** (`scripts/model_test.sh` = fitterAD's main rabbit_fit call with
  `--noFit --noHessian --noEDM`, `logs/model_test_row10.log`): the model reads its anchor from the HQ correction
  ("22 of 65 central values read from its runcard, 43 fixed by SCETlib's registration ... Config cross-check:
  0 refusing, 0 warning"), so #808's structural-0 HQ anchors pass, and builds the scale envelope; it then refuses
  "702 reco bins have non-positive sigma_reco at the anchor" (`param_model.py:362`, before the inert check at :369).
  Test artefact: this card's gen acceptance is |Y| [2, 2.5] only, so reco |yll| < 2 gets nothing.
- 11:51 Histmaker on the 759-bin test correction (`logs/histmaker_test_HQtest.log`): exit 0, 28.1 min, 147 GB RSS;
  card on it (`logs/card_test_HQtest.log`): exit 0, 3.5 min.
- 11:54-12:27 **Model test on the 759-bin card** (`logs/model_test_HQtest.log`): the model is built: anchor from
  the HQ correction (0 refusing keys), σ_reco > 0 everywhere, scale envelope (385/759 gen bins), priors N(0,1) on all
  12 `hq_*`, `_check_no_inert_params` passed, summary "759 cache bin(s) -> 759 gen bin(s) | fitting 57 of 65 SCETlib
  parameter(s) + 2 envelope nuisance(s) = 59 total (1 POI: alphaS)"; `lambda4_nu` frozen. Then a **segfault**:
  `dlopen` of XRootD's python extension -> `XrdTlsContext` static init -> `CRYPTO_get_ex_new_index` in
  `libtensorflow_framework.so.2`. Cause: `LatticeCSTerm.default_data_path()` lazily imports
  `wremnants.production.datasets.dataset_tools`, which does `import XRootD.client`, after rabbit has loaded TF. Known
  v69 environment issue (`studies/wremnants-pr-reviews/drafts/pr_lattice_massless_hq.md`: "import XRootD.client
  first"). Reproduced in isolation (`import tensorflow; from ...dataset_tools import getDataPath` -> rc 129); fixed
  without code change by `scripts/xrootd_first/sitecustomize.py` (imports XRootD at interpreter start; rc 0), now on
  by default in `scripts/env.sh`. Model test rerun 12:37 (`logs/model_test_HQtest_v2.log`).
- 12:37-13:12 **Model test v2** (`logs/model_test_HQtest_v2.log`): passes end to end. Model as before, then
  `NPDomainConstraints` ("np_model=tanh_2_softplus ... |Y| endpoint inf ... margin=0", 4 active conditions, λ4_ν
  frozen), `LatticeCSTerm` (21 ASWZ points, gamma_nu_points snapshot == loaded rules, pert=frozen massless kernel), prefit
  evaluated, `fitresults_modeltest.hdf5` written. 35 min wall (1850 s init), 27 991 CPU-s, 193 GB RSS. The two
  "lattice-only refit not converged" warnings are the usual trust-exact gtol-floor message (89 occurrences in earlier
  study logs). The printed saturated χ² is a 1-file-per-dataset prefit number and means nothing.
- 12:40 Bookkeeping: an over-broad string anchor in my own logbook edit deleted this Log section once; rebuilt from
  the session record (content unchanged).

---

## Result


**What kind of evidence this is.** Command and wiring tests, not physics results and not fits. Everything ran on
partial caches merged from the 221/231 production shards already built (the 10 missing shards are all qT [0, 0.5]
bins), with the histmaker on one file per dataset (`--maxFiles=1`). The production cache differs only by its
qT [0, 0.5] bins. The model test is fitterAD's main `rabbit_fit.py` call with `--noFit --noHessian --noEDM`: it builds
the model, the softplus constraints and the lattice term and evaluates the prefit once, with no minimisation. Costs were
measured at 16 threads on a node at load 900-1000 (768 hardware threads), so they are pessimistic in wall time.
Software everywhere: WRemnants worktree `WRemnants-hq-names` (main cccade8b + #808 at 12f56654, rabbit fdb007ca),
SCETlib `scetlib-s24-cache/build` (25579f9e, the tree the cache is built with, read-only), image v69 (`.flat/4d33086f`).

### 1. Open point 4 of #808: `hq_blend` / `hq_blend_c` are NOT inert

`_check_no_inert_params` refuses a fitted parameter whose Jacobian column has max |J| <= 1e-12 x max |J| (all columns).
The raw cache Jacobian at the anchor (759 bins, `jac_at_anchor_testcache.json`):

| parameter | max\|J_col\| / max\|J\| | max \|d ln σ / dθ\| | bins with J ≠ 0 | where |
|---|---:|---:|---:|---|
| `hq_blend` | 7.3e-5 | 9.1e-4 | 165 / 759 | qT 2-10 GeV, all \|Y\| (its window, qT [2.375, 9.5]) |
| `hq_blend_c` | 2.3e-6 | 4.7e-5 | 55 / 759 | qT 0.5-3 GeV, all \|Y\| (charm window, qT [0.7, 2.8]) |
| `tnp_b_qqDS` | 0 | 0 | 0 | already in `params.DEFAULT_FROZEN` |

Takeaway: both windows are 6-7 orders of magnitude above the threshold; the only exactly-zero column is the known
inert `tnp_b_qqDS`, which main freezes by default. `hq_blend_c` is small (≤ 5e-5 relative per unit θ): it will be weakly
constrained, by its prior. The same check inside the model on the folded (reco) Jacobian: §3.

### 2. What each step uses, and the gaps

| step | existing helper | invocation for this cache | gap the helper does not cover |
|---|---|---|---|
| merge | `workflows/scetlibCacheCondor.sh merge` | as in `261215-cache-build` Result §4 | fitterAD wants `<dir>/cache.{npz,conf}`: add a `fitlink/` dir of symlinks |
| correction | `scripts/corrections/cache_to_theorycorr.py` (WRemnants; the adcorr recipe of n4ll-nnlo-fit) | `scripts/make_corr.sh` | **HQ names**: works only with #808 (tested: no KeyError, all 12 `hq_*` identity-named). **Name**: `<FranksValsVars sidecar stem>_adcorrHQS24`, so the card's corr-based PDF/α_s lookup pairs with the sidecars. **Output dir**: not wremnants-data (the converter's `cache_to_theorycorr_mapping.json` would clobber the shared one) |
| histmaker | `workflows/histmaker_unfolding.sh` | `scripts/histmaker.sh` = the helper with `-e "--theoryCorr <ours + 4 sidecars> --pdfs ct18z msht20mcrange_renorm msht20mbrange_renorm --responseGenBinning theoryCorr"` (later args win) | helper's hard-coded theoryCorr list is the old LatticeNP one, no `--pdfs`/`--responseGenBinning` (overridden via `-e`); the worktree has no `wremnants-data/data` (I linked an overlay, below) |
| card | none usable: `workflows/fitter.sh`'s setup passes `--pdfUncFromCorr`, which main's setupRabbit rejects | `scripts/card.sh` = Arne's setupRabbit argv verbatim (= nominal adcorr card recipe) | new helper or a fix to fitter.sh (not done: outside scope) |
| fit | `workflows/fitterAD.sh --constraints --lattice --computeSaturatedProjectionTests` | §4 | **v69 + `--lattice` segfaults** (XRootD loaded after TF, via LatticeCSTerm's lazy `dataset_tools` import): env workaround `scripts/xrootd_first/sitecustomize.py`, on in `env.sh`; fitterAD has no way to pass the term's `data=` (which would also avoid it). `agent_setup.sh` cannot be used as-is: it takes `WREM_BASE` from the main checkout (no #808) and image `latest` (now 676c1d45, not the v69 the SCETlib tree is built in); use `scripts/env.sh`. QED off and softplus need nothing: the card's correction carries `qed_isr = off` and `tanh_2_softplus`/`softplus_s = 0.02`, which `NPDomainConstraints margin=0` reads. 65 params: the cache's registry, read as is |

**Data overlay.** The worktree had no `wremnants-data/data`. It now links to
`/ceph/.../alphaS/261216_chain_prep/wremnants-data/data`, which holds symlinks to the main checkout's data, with
`TheoryCorrections/` a real directory of per-file symlinks plus our corrections. The histmaker and the fit read the
correction from there (the param model re-reads it via `corr_config.py`), and the shared data dir stays untouched.
The worktree's `git status` is clean.

### 3. What was tested, on what

| test | input | result | wall / CPU / peak RSS |
|---|---|---|---|
| merge | 220 shards (qT ≥ 0.5) → `testcache` 759 bins; 21 shards → `rowcache` (\|Y\| < 0.15, 70 bins); 20 → `row10cache` (\|Y\| 2-2.5, 69 bins) | 65 names, 60 members | 70 s |
| raw Jacobian at anchor | testcache | §1 | 712 s / 10 878 CPU-s / **193 GB** (one value+Jacobian, 16 thr) |
| correction | rowcache, row10cache, testcache | accepted, 40 vars, finite; recorded config tanh_2_softplus, s = 0.02, bT_qT, blend+mum on, QED off, FranksVals anchor | rowcache 20 min / 17.7k CPU-s / 19.5 GB; testcache 3 h 20 min / 184k CPU-s / 194 GB |
| histmaker (helper) | adcorrAV (control), row10, testcache corrections | all exit 0; row cache refused by design (\|Y\| edge 2.5 must be a correction edge) | 28-35 min (≈27 min graph build) / ~2.6k CPU-s / 136-147 GB |
| card | the three histmaker outputs | exit 0; HQ cards pair the CT18Z sidecars by name, then exclude them | 3.5-4.7 min / 19-22 GB |
| model build | row10 card | anchor from the HQ correction, 0 refusing config keys; then refused (non-positive σ_reco in 702 reco bins: that card's gen acceptance is \|Y\| [2, 2.5]): test artefact | 4.6 min |
| model build (fitterAD main call, `--noFit --noHessian --noEDM`) | testcache card | **passes**: 759 cache bins -> 759 gen bins, "fitting 57 of 65 SCETlib parameter(s) + 2 envelope nuisance(s) = 59", N(0,1) priors on all 12 `hq_*`, inert check passed; `NPDomainConstraints` reads `tanh_2_softplus` from the card (4 active conditions, margin 0); `LatticeCSTerm` armed (21 ASWZ points, pert=frozen massless kernel); prefit evaluated, `fitresults_modeltest.hdf5` written. Needs the XRootD-first workaround (§2, fit row) | 35 min (31 min init) / 28k CPU-s / 193 GB |

### 4. Command list (run in this order once `hq_btqt_s24_261215` is merged)

```bash
# host shell
cd /home/submit/lavezzo/alphaS/WRemnantsHelpers
T=$PWD/studies/ad-stack-benchmark/261216-chain-prep           # scripts below; env.sh enters the v69 container with
                                                              # WREM_BASE=WRemnants-hq-names, SCETLIB_BUILD=scetlib-s24-cache/build
G=$PWD/studies/alphas-scan-discontinuity/scripts/mem_gate.sh
export CACHE_RUN_BASE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches
export SCETLIB_CONDOR_SRC=/work/submit/lavezzo/alphaS/scetlib-s24-cache
R=$CACHE_RUN_BASE/hq_btqt_s24_261215
CE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS
D=$(date +%y%m%d)
TAG=scetlib_dyturbo_LatticeNPLambda4Bugfix_FranksValsVars_CT18Z_N3p0LL_N2LO_adcorrHQS24

# 0. merge (L4, orchestrator) + the cache dir fitterAD/make_corr expect
SING_IMAGE=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69 \
    workflows/scetlibCacheCondor.sh merge hq_btqt_s24_261215 --check 3
mkdir -p $R/fitlink && ln -s ../merged/hq_btqt_s24_261215.npz $R/fitlink/cache.npz \
                    && ln -s ../merged/hq_btqt_s24_261215.conf $R/fitlink/cache.conf

# 1. massive theory correction from the cache central (~190k CPU-s, ~195 GB; ~1-1.5 h at 64 threads on a quiet node)
mkdir -p $CE/${D}_theorycorr_hqs24
DONE_RE="evaluated   1/40|Traceback|Killed" NTHR=64 $G 260 $CE/${D}_theorycorr_hqs24/make_corr.log -- \
    $T/scripts/env.sh bash $T/scripts/make_corr.sh $R/fitlink $CE/${D}_theorycorr_hqs24 $TAG 64
#    -> $CE/${D}_theorycorr_hqs24/${TAG}_CorrZ.pkl.lz4, symlinked into the worktree's wremnants-data overlay

# 2. histmaker (helper workflows/histmaker_unfolding.sh, -j 300; ~2-2.5 h, 8-9 GB output; >= 150 GB RSS)
setsid nohup $T/scripts/env.sh bash $T/scripts/histmaker.sh $TAG hqs24adcorr > $T/logs/histmaker_hqs24.log 2>&1 < /dev/null &
#    -> $CE/${D}_histmaker_dilepton_unfolding/mz_dilepton_hqs24adcorr.hdf5   (the writer's "Output saved in" line is authoritative)

# 3. card (Arne's setupRabbit argv; minutes)
$T/scripts/env.sh bash $T/scripts/card.sh $CE/${D}_histmaker_dilepton_unfolding/mz_dilepton_hqs24adcorr.hdf5 $CE/${D}_Z_2D_card_hqs24 \
    > $T/logs/card_hqs24.log 2>&1
CARD=$CE/${D}_Z_2D_card_hqs24/ZMassDilepton_ptll_yll_adexclpdf/ZMassDilepton.hdf5

# 4. baseline fit (Stage 24 physics: lambda4_nu frozen as Arne; hq_mum_* float). Under the timing HARD RULE prefix
#    `taskset -c <128 physical cores>` and record cores/nproc/load. mem_gate re-splits with bash -c: -f single-quoted inside.
mkdir -p $CE/${D}_hqs24_fits
NTHR=128 $G 330 $CE/${D}_hqs24_fits/S24BASE.log -- $T/scripts/env.sh bash $PWD/workflows/fitterAD.sh $CARD \
    -c $R/fitlink -o $CE/${D}_hqs24_fits -p S24BASE --constraints --lattice --computeSaturatedProjectionTests \
    -f "'threads=128 signal_proc=Z -v 4 --freezeParameters lambda4_nu'"
#    -> fitresults_S24BASE.hdf5 (+ _sat); then the standard post-fit deliverables (pullsAndImpacts.sh, plotPtll.sh, plotNPFunctions.sh)
```

**Cost of the real run** (estimates from the tests above and from precedent; the node's load sets the wall time):
- correction: ~190k CPU-s (≈250 CPU-s/bin × 770), ~195 GB; ≈1-1.5 h at 64 threads on a quiet node, 2-3 h at today's
  load 900-1000. Output `$CE/<D>_theorycorr_hqs24/` (~MB).
- histmaker: local, as every past adcorr histmaker (no condor wrapper exists for it). The n4ll-nnlo-fit run of the same
  command took 2 h 05 min (event loop 7283 s at -j 256 + 4 min graph build); the 1-file tests here spend ~27 min in graph
  build at -j 16. Expect 2-2.5 h, ≥ 150 GB RSS (147 GB at -j 16 on 1 file), 8-9 GB output in
  `$CE/<D>_histmaker_dilepton_unfolding/` (the helper's dated dir).
- card: minutes (n4ll: 71 s; tests: 3.5 min), ~85 MB, `$CE/<D>_Z_2D_card_hqs24/`.
- fit: Arne's Stage 23 MAIN took 8 h 39 min and its projected saturated fit 7 h 17 min at 256 threads, ~200 GiB; one
  value+Jacobian here already peaks at 193 GB, so gate at ~330 GB (the y35 budget). Output `$CE/<D>_hqs24_fits/`.

Choices in these commands that differ from Arne's Stage 24 (all are our standard; flagged, not decided here):
- histmaker: main's defaults `--muonScaleVariation onnxReweight --cvhBadModules sf` (Arne: `smearingWeightsSplines`,
  `none`), and the correction is the massive one (route B) where Arne had the massless adcorrAV and a live massive/massless
  ratio. So the card is not Arne's and his NLLs are not a numerical reference.
- fit: fitterAD's cold start and gtol 1e-6 (Arne: seeded, 1e-8), `NPDomainConstraints` (same conditions as his
  `NPAllYDomainConstraints`), fitterAD's main call also runs `--globalImpacts`, threads 128 (his 256).
- `--quarkMassCorr MiNNLO_Zbb` stays in the histmaker (it is in Arne's and the nominal command), and the card keeps
  `pdfMSHT20mb/mcrange` and `mb_up`, next to a massive SCETlib prediction with HQ nuisances: whether that double-counts
  b-mass effects is a physics question (Open questions).

### 5. Physics read

The chain carries Arne's Stage 24 collider model (massive b and c matched in b_T space, 12 HQ nuisances, all-Y softplus
TMD, no SCETlib QED) through our standard tools without any WRemnants change beyond #808. In route B the central
mass effect enters through the card's correction (cache central / MiNNLO) and the param model self-normalises, so at
the anchor the prediction is MiNNLO × σ_massive / MiNNLO and the θ-derivatives are the cache's. For orientation, the
massive central over the massless production adcorrAV central at the same FranksVals tune is −4.4 % at qT < 1 GeV,
crosses 1 at qT ≈ 5 GeV, peaks at +1.35 % around 8 GeV and is flat (−0.1 %) above 20 GeV (|Y| < 0.15; two different
caches, so code/precision differences are folded in): the expected shape of b/c mass effects in the Sudakov region,
a reshaping of the low-qT spectrum. The HQ window nuisances act exactly where their windows are: `hq_blend` on
qT 2-10 GeV with ≤ 0.09 % per unit θ, `hq_blend_c` on qT 0.5-3 GeV with ≤ 0.005 %. Both are therefore real but
small directions, constrained mainly by their unit priors (nothing here measures that), and `_check_no_inert_params`
correctly keeps them. Nothing here is a fit: no number in this task bears on α_s.


---

## Findings

<!-- One line each. A finding that generalizes beyond the parent study → tell the
     orchestrator; it belongs in ../../../knowledge/. -->

1. `hq_blend` / `hq_blend_c` are not inert at θ = 0 on the Stage 24 cache (max|J_col|/max|J| = 7.3e-5 / 2.3e-6 vs the
   1e-12 threshold; nonzero exactly on their qT windows); the model build passes. #808 open point 4 is closed. —
   (evidence: `jac_at_anchor_testcache.json`, `logs/model_test_HQtest_v2.log`)
2. In wmassdevrolling v69 any `--lattice` fit segfaults at LatticeCSTerm construction unless XRootD is imported before
   TF (the term lazily imports `dataset_tools` -> `XRootD.client`). Workaround: a `sitecustomize.py` importing
   `XRootD.client` on PYTHONPATH, or `data=<npz>` on the -r line. Generalises (every v69 lattice fit): knowledge
   candidate (`runtime_bootstrap.md`). — (evidence: `logs/model_test_HQtest.log`, isolation test in Log 12:37)
3. `workflows/fitter.sh` setup stage is stale on main (`--pdfUncFromCorr` is not a setupRabbit option); there is no
   workflows/ helper for the AD card. — (evidence: Log 08:40)
4. With `--responseGenBinning theoryCorr`, the histmaker needs the |Y| acceptance edge 2.5 to be an absY edge of the
   correction; the qT range may be partial. — (evidence: `logs/histmaker_test_HQrow.log`)
5. Naming the new correction `scetlib_dyturbo_LatticeNPLambda4Bugfix_FranksValsVars_CT18Z_N3p0LL_N2LO_adcorr<X>` (the
   adcorrAV convention) makes Arne's setupRabbit argv work unchanged: the corr-based PDF/α_s lookup needs the nominal
   name to prefix-extend the sidecar stem (n4ll-nnlo-fit 261112-theory-corr Finding 1). — (evidence: `logs/card_test_HQrow10.log`)
6. Costs for this card (65 params, 1e-3 precision): one value+Jacobian on 759 bins = 10.9k CPU-s, 193 GB RSS; the
   correction = ~250 CPU-s/bin (~190k CPU-s for 770 bins), 194 GB; the model build (inert check + envelope) ~31 min at
   16 threads. — (evidence: `logs/jac_at_anchor.log`, `logs/make_corr_{row,test}.log`, `logs/model_test_HQtest_v2.log`)

---

## Open questions

- b-mass double counting: the histmaker keeps `--quarkMassCorr MiNNLO_Zbb` and the card keeps `pdfMSHT20mb/mcrange` +
  `mb_up`, now next to a massive SCETlib prediction with 12 HQ nuisances (also true of Arne's chain). Physics question
  for Luca/Arne; check against AN-25-085 before the baseline is quoted.
- Histmaker muon defaults: main's `onnxReweight`/`sf` (used here) vs Arne's `smearingWeightsSplines`/`none`. A
  decision for the orchestrator; it only matters for comparing to Arne's NLLs, which route B does not do anyway.
- Fix candidates, not done (outside scope, no WRemnants/helpers code changes by workers): fitterAD option for the
  lattice `data=`; an AD card helper in `workflows/` (or fixing `fitter.sh`); `agent_setup.sh` with a `WREM_BASE`
  override and the v69 image for SCETlib-v69 builds.
- `hq_blend_c` moves σ by ≤ 5e-5 per unit θ: whether the data constrain it at all (it will sit on its prior) is for the
  fit.
- Test outputs to delete once L5 is done: `/ceph/.../alphaS/261216_chain_prep/` (test caches, corrections, cards,
  model-test fitresult) and the three `mz_dilepton_chainprep*maxF1.hdf5` (2.2 GB each) in
  `/ceph/.../alphaS/261216_histmaker_dilepton_unfolding/`. The overlay holds three test-named correction symlinks.
