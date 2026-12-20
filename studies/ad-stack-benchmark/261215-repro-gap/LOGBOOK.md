---
title: Stage 23/24 reproduction gap on sigmaul/main
slug: 261215-repro-gap
study: ad-stack-benchmark
status: done          # active | done | paused | abandoned
created: 2026-12-15
updated: 2026-12-15
owner: study-worker
---

# Stage 23/24 reproduction gap on sigmaul/main

**Task:** What exactly is needed to reproduce Arne Reimers's Stage 23 chain (and the Stage 24 variant) end-to-end (AD cache -> histmaker -> correction -> setupRabbit -> rabbit fit) on SCETlib `autodiff-sigmaul` afaf4b08 and WRemnants `main` cccade8b, instead of his pinned builds and local patches? (read-only scoping)

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---


## START HERE (status as of 2026-12-15)

- **Answer:** Stage 23/24 cannot be reproduced on plain sigmaul afaf4b08 + WRemnants main cccade8b today. The SCETlib
  physics is all upstream (MR39 HQ `bT_qT`, gamma_nu_points, softplus !48), but the WRemnants HQ name bridge is
  missing. Without it, both the param model and `cache_to_theorycorr.py` raise `KeyError` on every `hq_*` name.
  Arne's fixed-massless-denominator model is also not upstream, and main refuses his tanh_2 card against a softplus
  cache. Stage 24 needs 65 AD slots against `kMaxParams = 64`. None of his caches can be reused: they are softplus
  through a runtime switch, which sigmaul reads as plain tanh_2, so a new cache build is needed anyway.
- **Next action:** none for this task. Luca's decisions are in `## Result` §5.
- **Blocking on:** nothing for this task. The reproduction itself is blocked on §5 items 1–3.
- **Running:** nothing (read-only scoping; no builds, fits or caches).

---

## Log

### 2026-12-15
- Read Arne's Stage 22/23/24 records (`/work/submit/areimers/alphas/codex-scetlib-ad/scetlib_sigmaul_261026/{22,23,24}_*`),
  the Stage 23 recipe (`/work/submit/areimers/alphas/scetlib_sigmaul_261026/scripts/23_hq_btqt_matching_windows/`, incl.
  `base.conf` = the Stage 23 runcard, `build_cache_piece.sh`, `run_fit.sh`), the 12-14 handoff (`HANDOFF.md`,
  `STAGE14_REFERENCE.md`, `patches/`), and `../../ad-fit-speed/261214-areimers-replay/LOGBOOK.md` (Stage 22 build
  audit, not redone).
- `git fetch` only. SCETlib `origin/autodiff-sigmaul` = afaf4b08. WRemnants `upstream/main` = cccade8b. Everything
  was read via `git show` / `git grep` on refs, and no working tree was touched.
- Ancestry: Arne's SCETlib pin bbe517f (merged MR39) IS an ancestor of afaf4b08 (65 commits later). Since then only
  QED ISR, gamma_nu_points, condor driver, tf_native and softplus commits have landed. `Heavy_quark.hpp` and the HQ
  sources are unchanged since bbe517f. Stage 14 pin c5bf32f is not on sigmaul, and the MR17 hashes 069c326a/6ab371a8
  are not in our clone. Their content landed rebased as `gamma_nu_points` (f0eb3fd2 … 37246f76).
- WRemnants: Arne's base is Luca's fork 74c7e3e (not on main) plus `stage14_from_upstream_wremnants.patch` and
  `stage22_wremnants.patch`. His lattice term equals e0298952 (sha c9e6f111…), which is on main. Main has since added
  431d5db1 (`massless_hq` for pert=frozen with HQ).
- Rabbit: Arne 1ca5add is an ancestor of our production fdb007ca (143 commits behind), with no local rabbit patches.
- Registry: read `_build_registry()` in `src/qT/ad/ad_context.cpp` on sigmaul and checked it against the names in
  Arne's readable Stage 22 cache (`.../22_hq_btqt_lattice_default_uncertainties/cache/full770/cache.npz`,
  `names.npy` = 61 entries). Count in §2.
- Read the Stage 22 cache `setup.npy`: `np_model = tanh_2` in its runcard, with softplus carried as a separate setup
  key `np_rapidity_softplus_s = 0.02` (Arne's runtime switch). Read the card meta of his collider card (readable):
  setupRabbit + histmaker commands on 74c7e3e, correction `..._FranksValsVars_CT18Z_N3p0LL_N2LO_adcorrAV`, with
  correction config `np_model = tanh_2`, no `[Heavy_quarks]`, no `[QED]`. The card has 3673 systs and processes
  Other/PhotonInduced/Zmumu/Ztautau.
- Read access probe (2026-12-15) for the inputs that matter:
  - Readable now: Stage 22 cache npz, the massless reference `reference.json` + `anchor.npz`, the Stage 22 seed
    `original_common_start_with_default_eight_HQ.hdf5`, and Arne's collider card file (its directory listing is
    not readable).
  - Not readable: Stage 23 cache/conf (`.../23_hq_btqt_matching_windows/cache/full770/`), the Stage 23 seed and
    protected MAIN, all Stage 23 fitresults, Arne's beam-grid root (`.../08_heavy_quark_cache_261030/.../beamfunc`),
    Stage 22/23 `main.json` and `*_resources_*.json`, the Stage 23 `logs/`, and all of Stage 24 `data/`.
- GitLab open MRs: no capacity MR. !45 (bendavid, HQ two-loop primary, "+1 nuisance") would add HQ parameters.
  !42 (dwalter, kappa_F polynomial below grids) may be related to Stage 22's two documented mixed-HVP failures near a
  muF interpolation transition. This is unverified. WRemnants open PRs: none for HQ.

---

## Result

**What kind of evidence this is.** This is read-only code and record scoping. No software was built and nothing ran.
Every "on sigmaul/main" statement comes from `git show`/`git grep` on `origin/autodiff-sigmaul` afaf4b08 and
`upstream/main` cccade8b. Arne's timings and memory are his own records (submit82, 256 SCETlib threads, v67 image,
LLVM 22.1.6), so on our setup (v69, LLVM 23, threads=128) they are only indicative. Nothing here tests whether the
upstream code reproduces his numbers; only a rebuild plus a fit can do that.

### 1. Arne's local patches vs sigmaul/main

The patch sets are the SCETlib `stage22_scetlib.patch` (on MR39 bbe517f, 13 files),
`23_.../patches/ad_capacity_65.patch`, and on WRemnants `stage14_from_upstream_wremnants.patch` plus
`stage22_wremnants.patch` (on fork 74c7e3e).

| Piece (where) | What it does | Status upstream | Evidence |
|---|---|---|---|
| HQ `bT_qT` selection, N3LL HQ kernel, 8 HQ TNPs, `hq_blend*`, `hq_mum_*` registration (SCETlib) | the physics | **On sigmaul** (MR39 bbe517f, an ancestor of afaf4b08). HQ sources unchanged since. | `ad_context.cpp::_build_registry`; `git diff --stat bbe517f origin/autodiff-sigmaul` |
| All-Y softplus L2(Y), AD context, fingerprint (SCETlib) | Arne: `np_rapidity_coefficient(...)` selected by a *runtime* `rapidity_softplus_s` on top of `np_model = tanh_2` | **Superseded** by !48 (a8dff18e/801fe8fe → afaf4b08). It is selected in the runcard (`np_model = tanh_2_softplus`, `softplus_s = 0.02`) and joins the fingerprint as rules v26. The same map, a = c/s + ln q0 + (λ2−c)/(s q0), b = δλ2/(s q0), c = 0.4. Only Arne's z < −650 long-double tail branch is absent. | `include/scetlib/qT/NP_models_formulas.hpp` |
| MR17 `gamma_nu_points` interface (SCETlib) | lattice CS kernel at fixed (bT, μ) | **On sigmaul**, rebased (f0eb3fd2 … 37246f76), plus `massless_hq` opt-in | `py/qT/DrellYanAD.cpp:14985` |
| `ReadOnlyMemoryBuf` / `load_bin_rules_buffer` borrowed-buffer rule load (SCETlib) | load rules from an in-RAM npz without a copy | **Missing**. Not needed for physics: a compact 770-bin cache is ~0.5 GB. | `git grep` finds nothing |
| `kMaxParams` 64 → 65 + clad Hessian ranges `p[0:64]` (SCETlib) | room for 65 AD coordinates | **Missing**: sigmaul is at 64 and no MR is open. On sigmaul it touches `ad_data.hpp` + 22 sites in `ad_derivs_clad.cpp` (the gnu_point wrappers exist there too). | `ad_data.hpp:32`, `ad_derivs_clad.cpp:134/177/237/272` |
| `NPAllYDomainConstraints margin=0 softplus_s=0.02` (WRemnants) | λ2_ν ≥ 0, λ4_ν ≥ 0, 3λ∞²λ4 + L2(0)³ ≥ 0, b ≥ 0 or λ4 ≥ 0 | **Superseded** by #807: `np_damping_wall.NPDomainConstraints margin=0`. It reads the softplus width from the *card's* correction config, so it needs a softplus card. | `np_damping_wall.py:324-530`, README §All-rapidity |
| `rapidity_model.py` + `param_model.py` softplus hooks (WRemnants) | u, v fit coordinates, λ2 = 0.4 + 0.5u, δλ2 = 0.5v | **Equivalent on main**: REPARAM `lambda2`/`delta_lambda2` = ("unit", 0.5). Main has no `rapidity_physical` reader. | `params.py` REPARAM |
| `xsec_backend.configure(..., softplus_s=)` (WRemnants) | pass the width to SCETlib | **Superseded**: the runcard carries it. | `xsec_backend.py:79` |
| `lattice_cs_term.py` = e0298952 (WRemnants) | ASWZ term, `ydata=lattice pert=frozen alphas_frozen=0.1168 syst=Jnf nfscheme=full nfmatch=4.18 offset=min rules=require` | **On main**, with these as the *defaults*, plus 431d5db1 (`massless_hq=True` under pert=frozen with HQ on). Same physics (massless frozen kernel). | `lattice_cs_term.py:66-100` |
| HQ name bridge: `EXPLICIT_NAMES` identity for `hq_*`, `STRUCTURAL_CENTRAL` = 0, impact groups `scetlibHQ{,cs,cusp,beam,primary2,windows,matchingScales}` (WRemnants `params.py`, Stage 22 patch + Stage 23 `helpers/registry.py`) | lets the param model register HQ coordinates | **Missing — hard blocker.** `params.rabbit_name` raises `KeyError` for any unknown name, and both `SCETlibADParamModel` (`param_model.py:318`) and `cache_to_theorycorr.py:456` call it on every cache name. Priors need no code: a name outside `FREE_PARAMS` gets σ = 1, as Arne wants. | `params.py:62-80` |
| `HeavyQuarkSCETlibADParamModel` (WRemnants) | divides the live massive σ(θ) by a fixed massless anchor (`massless_reference=… sha256=…`) instead of self-normalising, so that a massless card plus a massive cache keeps the central mass effect | **Missing.** Main always self-normalises (`param_model.py:351`). Main also refuses this combination: `Nonperturbative.np_model` is a `CORR_REFUSE_KEYS` entry, and the card's correction is `tanh_2` while a sigmaul softplus cache is `tanh_2_softplus`. | `heavy_quark_param_model.py` in the Stage 14 patch; `params.py:492` |
| Rabbit | — | No local patches. Arne's 1ca5add is an ancestor of production fdb007ca (143 commits behind). Every flag he uses exists on fdb007ca. | `git merge-base --is-ancestor` |

Takeaway: the physics code is upstream on the SCETlib side. Two kinds of pieces are missing: the WRemnants glue that
lets HQ parameters through (the bridge, and his normalisation model), and the 65th AD slot.

**Arne's caches cannot be reused, on either route.** The Stage 22 cache's runcard says `np_model = tanh_2`, and the
softplus sits only in `setup['np_rapidity_softplus_s']`. sigmaul therefore reads it as quadratic tanh_2, or refuses
its fingerprint. The Stage 23 cache is the same kind and is also unreadable for us. A new cache built on sigmaul is
required.

### 2. AD registry size on sigmaul (counted from `_build_registry`)

Order and conditions are as in `src/qT/ad/ad_context.cpp` on afaf4b08, for Arne's runcard (§3) with softplus
(`tanh_2_softplus` registers the same four `np_eff_*` as tanh_2; only tanh_6 adds λ6). The rows are:
- `alphas`: 1.
- `np_eff_{lambda_inf, lambda2, lambda4, delta_lambda2}`: 4.
- `np_gnu_{lambda_inf, lambda2, lambda4, b0_bmax}`: 4 (λ∞,ν = 2 ≠ 0).
- `tnp_*`: one per key in `[TNPs]` (`variations.py`). He lists 10: γ_cusp, γ_μq, γ_ν, s, b_qqV, b_qqbarV, b_qqS,
  b_qqDS, b_qg, h_qqV.
- Profile scales: 5 (`diff_scales = 1`: κ_R, x1, x2, x3, κ_F).
- HQ TNPs cs/cusp/beam/primary2 × b, c: 8 (primary2 because fixed order ≥ NNLO).
- `hq_blend`, `hq_blend_c`: 2 (needs `heavy_quark_blend_nuisances` and the combined regime).
- `hq_mum_b`, `hq_mum_c`: 2 (needs `heavy_quark_mum_nuisances`).
- `hq_tnp_ic`: 0 (CT18Z has no fitted charm).
- `pdf_eig0..28`: 29.

| Configuration | HQ coords registered | Total AD params | Fits `kMaxParams = 64`? |
|---|---|---:|---|
| Stage 22 (8 HQ TNPs) | 8 | **61** (= the 61 `names.npy` entries of Arne's Stage 22 cache) | yes |
| Stage 23-fit-like (+2 windows, mum *not* registered) | 10 | **63** | yes |
| Stage 23 as Arne built it, = Stage 24 (+2 windows +2 mum) | 12 | **65** | **no** (Arne's 65 patch) |

Takeaway: freezing in rabbit does not free a slot, because the registry is a property of the cache. Stage 24 needs
65 unless one registered coordinate is dropped. A candidate, **not verified**: leaving `b_qqds` out of `[TNPs]` drops
`tnp_b_qqDS`, and `params.DEFAULT_FROZEN` calls it "inert for the Z (zero Jacobian column)". That gives 64. It would
need a Jacobian check before anyone relies on it. Any future HQ nuisance (open MR !45 adds a "+1" one) adds slots too.

### 3. Command chain with our tools (route B, "our standard"; deviations flagged ⚑)

**Runcard.** Start from WRemnants `scripts/rabbit/scetlib_ad/conf/Z_CT18Z_N3p0LL_FranksVals.conf`, which differs
from Arne's resolved Stage 23 runcard (`.../scripts/23_hq_btqt_matching_windows/base.conf`) only as follows. Every
other key, including NP anchors λ2 = λ4 = 0.4, λ2_ν = 0.15, λ∞,ν = 2, b0/bmax_ν = 1, already matches.
- `[Grid_Y] values = [0, 0.15, 0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5, 1.8, 2, 2.5]` (11 |Y| × 70 qT × 1 Q = 770 bins).
  Ours extends beyond 2.5.
- `[Integration] target_precision_rel = 1.e-3`, `target_precision_abs = 0.` ⚑ Ours is 1e-4 / 1e-8, so Arne's is 10×
  looser. It drives cache cost.
- `[QED] qed_isr = off`, with `qed_kappa` removed ⚑. Required: sigmaul 581d6846 makes QED ISR and HQ mass effects
  mutually exclusive. Our B′ nominal has SCETlib QED on. The card keeps `pythiaew_ISR` (still a main default) as
  Arne's does.
- `[Nonperturbative] np_model = tanh_2_softplus`, `softplus_s = 0.02` ⚑. This replaces Arne's runtime switch, and the
  card's correction must carry the same setting.
- `[Heavy_quarks]`, copied from `base.conf`. The non-defaults are `bottom_mass_effects = yes`,
  `charm_mass_effects = yes`, `heavy_quark_blend_nuisances = yes` and `heavy_quark_mum_nuisances = yes` (Stage 24) or
  `no` (Stage 23-fit-like, 63 params). Defaults already give `bT_qT`, an `n3ll` kernel, `heavy_quark_nuisances = yes`,
  the combined regimes and msbar decoupling.

**Cache** (needs the bridge only for its in-fit use; the build is SCETlib-only):
`workflows/scetlibCacheCondor.sh build` (v69), then `submit <name> -c <runcard>`. The wrapper passes
`--n-train 9`, and `prepare_cache.py` defaults give all 29 CT18Z eigenvector pairs, `--as-pair auto`
(CT18ZNNLO_as_0116/0120) and the muF pair: Arne's 60 members, n_train 9, n_train_var 3, `diff_scales = 1`,
`fo_resolve_muR`. Then `status/resubmit`, and `merge <name> --check 3`.
- ⚑ Arne built locally (`prepare_cache.py` functions, one shard process at a time, 256 threads, 8 shards plus a
  4-bin pilot).
- ⚑ Beam grids: ours (`/work/submit/lavezzo/alphaS/scetlib-cms/share/scetlib/beamfunc`, ~1.0 GiB) are not Arne's
  (1.89 GiB, unreadable). That is self-consistent for our own chain, but it is one more reason his numbers are not
  bitwise targets.
- ⚑ Image v69 / LLVM 23 vs his v67 / LLVM 22.1.6, with the same clad commit 405bfe86.
- Stage 24 additionally needs the 65 build (§5 item 3).

**Theory correction (route B only):** `python scripts/corrections/cache_to_theorycorr.py --cache <c>.npz --conf <c>.conf
--minnlo <histmaker>.hdf5 --nominal-name <name> [--minnloStyle production]`. This is the same converter as for our
production `adcorrAV`, and its central is the massive, softplus calculation. It **raises without the HQ bridge**
(`rabbit_name` on `hq_*`). Only the central is needed, because the card excludes the correction's variation
templates.

**Histmaker:** `scripts/histmakers/mz_dilepton.py --axes yll ptll --csVarsHist --theoryCorr <new_central>
<..._pdfvars> <..._pdfas> <MSHT20mcrange_pdfvars> <MSHT20mbrange_pdfvars> --pdfs ct18z msht20mcrange_renorm
msht20mbrange_renorm --unfolding --poiAsNoi --unfoldingAxes ptVGen absYVGen helicitySig --unfoldingInclusive
--quarkMassCorr MiNNLO_Zbb --responseGenBinning theoryCorr --maxFiles -1 --postfix adcorr`. That is Arne's own
command, read from the card meta.
- ⚑ He ran it on WRemnants 74c7e3e with `--muonScaleVariation smearingWeightsSplines --cvhBadModules none`. Main's
  defaults are `onnxReweight` and `sf`; decide which.
- ⚑ On main the signal process is "Z", so the model needs the token `signal_proc=Z`.

**Card:** `setupRabbit.py -i <hm>.hdf5 --fitvar ptll-yll --noi alphaS --npUnc none --axlim ptll 0j 44j --realData
--excludeNuisances '^(resumTNP|scetlibNP|resumScaleZ|resumFOScaleZ|resumTransitionFOScale|scetlib_dyturbo.*pdfas.*|scetlib_dyturbo.*CT18Z.*pdfvars.*)'
--storeResponseMatrix --responseMatrixGenBinning response --pseudoData nominal --postfix adexclpdf`, which is Arne's
command verbatim. NB it *keeps* `pdfMSHT20mbrange/mcrange` and `mb_up` alongside the HQ nuisances (Open questions).

**Fit, MAIN:** `workflows/fitterAD.sh <card> -c <cachedir> -o <out> -p <PF> --constraints --lattice
--computeSaturatedProjectionTests -f "threads=128 signal_proc=Z -v 4 --freezeParameters '^(lambda4_nu|hq_mum_b|hq_mum_c)$' --saveHistsPerProcess"`
(Stage 24: `'^lambda4_nu$'`). Differences from Arne's MAIN argv (`23_.../EXACT_COMMANDS.md`):
- ⚑ Model `SCETlibADParamModel` (self-normalised, massive card) vs his `HeavyQuarkSCETlibADParamModel
  massless_reference=…` (massless card ÷ fixed massless anchor). At the central these are equivalent up to the
  correction's binning (same 770-bin grid). The derivatives in θ are identical.
- ⚑ `--minimizerGtol 1e-6` (fitterAD, per `n4ll-nnlo-fit/261115-tolerance`) vs his 1e-8. Add `--minimizerGtol 1e-8`
  in `-f` to match him (argparse last wins).
- ⚑ Constraints: main's `NPDomainConstraints margin=0` vs his `NPAllYDomainConstraints margin=0 softplus_s=0.02`.
  These are the same conditions, provided the card's correction is softplus.
- `--lattice` adds `--regularizationStrength 8`, which the term divides out; the options equal his (main defaults).
- ⚑ fitterAD's MAIN adds `--globalImpacts --globalImpactsDisableJVP`, which he ran only in the projected call.
- ⚑ threads 128 (our ceiling rule) vs his 256.
- ⚑ Start: fitterAD is **cold** from the anchor. Arne used a covariance-free **seed** via `--externalPostfit` (Stage 22:
  Stage 13 MAIN + 8 HQ zeros, readable now; Stage 23: + 4 zeros, unreadable; Stage 24: warm from Stage 23 MAIN). His
  seed is aligned to *his* card's 3,728 parameters, so it only transfers to his card. `--seedFrom` (memory note) is not
  on production rabbit fdb007ca.

**Fit, projected saturated:** fitterAD's second call (`--externalPostfit <main> --noFit --computeSaturatedProjectionTests
--minimizerWarmStart auto`, spectral preconditioning, gtol 1e-5) matches his POSTFIT, except ⚑ he also ran
`--doImpacts --globalImpacts --globalImpactsDisableJVP --saveHistsPerProcess` in it.

**Route A (Arne-faithful, to cross-check his NLLs)** has these steps:
- His card (readable).
- A port of `HeavyQuarkSCETlibADParamModel` with his `reference.json`/`anchor.npz` (readable; anchored on our
  `pdf62_y35_260921_y25/cache.conf`).
- The bridge.
- A main code change to accept a tanh_2 correction against a tanh_2_softplus cache. The two are value-identical at
  λ2 = 0.4, δλ2 = 0, but main refuses the pair, and `NPDomainConstraints` would read the card's quadratic form.

None of this is upstream, so route A is a fork, not "our tools".

### 4. Cost from Arne's records

| Step | Arne (Stage 23, 65 params, 256 threads, submit82) | Note for us |
|---|---|---|
| Capacity rebuild | 1 min 45 s | trivial |
| Cache pilot, 4 bins | 4 h 59 min, 3.23 MB | the lowest-qT bins dominate |
| Cache, 8 shards, 766 bins | **61,454 s ≈ 17.1 h** wall, run sequentially; shard 0–64 (lowest qT) alone took 9.4 h | ≈ 4,400 core-h + 1,300 pilot |
| Shard memory | admission forecasts 96.8 GiB (62-bin shard), 283.6 GiB (128-bin) | condor jobs are a few bins each; pilot first |
| Merge | 43 s; archive **536 MB** (compact v25 rules; Stage 22: 228 MB rules + 306 MB FO) | tiny vs our QED caches (merge 633 GiB) |
| Fit MAIN | Stage 22: 4 h 59 min; Stage 23: **8 h 39 min** (7 h 02 min minimisation, 55 it; Hessian 1,701 s); ~250 s/iteration; peak RSS **~195–200 GiB** | at threads=128 expect slower; mem_gate ~250 GB |
| Fit projected saturated | Stage 22: 6 h 07 min; Stage 23: **7 h 17 min** (61 it), ~202 GiB | |
| Stage 24 MAIN | warm from Stage 23; 83 it to NLL 376.5015 (−8.0 vs Stage 23), then his wrapper crashed serialising `inf` (exit 1, metadata-only HDF5) | **No qualified Stage 24 MAIN or covariance exists yet**, so no σ(α_s) reference |

Route B adds a correction run (minutes) + histmaker (~2 h on our node) + setupRabbit (minutes).

### 5. Blockers and decisions for Luca (ranked)

1. **WRemnants HQ name bridge (blocker, both routes).** It needs a PR to main: identity `EXPLICIT_NAMES` for the 8–12
   `hq_*`, `STRUCTURAL_CENTRAL` = 0, and the HQ impact groups. Decide whether Arne upstreams his
   `stage22_wremnants.patch` + `registry.py` or we write it. Workers do not.
2. **Normalisation route.** Two options:
   - **B (our standard):** a new massive softplus correction → main histmaker → card → plain
     `SCETlibADParamModel`. Needs only item 1. The card differs from Arne's (main revision, muon defaults), so his
     NLLs (Stage 22 387.963399, Stage 23 384.507873) are **not** a numerical cross-check, and our own baseline fit
     becomes the reference.
   - **A (Arne-faithful):** port `HeavyQuarkSCETlibADParamModel` + the massless reference, plus a main change for the
     tanh_2-card / softplus-cache refusal and the constraint form. His numbers are comparable only on this route.

   For a speed/memory benchmark B is sufficient.
3. **Configuration vs capacity.**
   - Stage 23-fit-like (windows floating, mum *not registered*): 63 params, runs on plain sigmaul.
   - Stage 24 (or Stage 23 exactly as Arne built it): 65. It needs either an upstream `kMaxParams` 65 MR (none open)
     or dropping one inert registered coordinate (`b_qqds` → 64, to be verified).
4. **QED.** HQ forces SCETlib QED ISR off (sigmaul 581d6846). The HQ fit is therefore not our B′ nominal; it uses
   Pythia ISR templates, as Arne's does.
5. **Baseline SCETlib and fit settings.**
   - Plain afaf4b08, or with dwalter !40/!41/!42 as the floor. !42's κ_F fix might touch Stage 22's documented
     mixed-HVP failures near a μF interpolation transition (unverified).
   - gtol 1e-8 (Arne) vs 1e-6 (ours), and a cold vs seeded start: set these once for all benchmark variants.
   - Our beam grids vs Arne's (unreadable): fine for a self-consistent chain.

**Physics read.** Arne's Stage 23/24 is our standard massless analysis with a different collider model: massive b/c
in matched bT space (MR39 `bT_qT`), 8–12 HQ nuisances on top of the usual SCETlib parameters, and the all-Y softplus
TMD. The SCETlib side of that model is now entirely on sigmaul, so a rebuilt cache should implement the same
calculation, up to the compiler and beam-grid differences above. What is not upstream is bookkeeping, but
consequential bookkeeping:
- Without the name bridge the HQ parameters cannot reach rabbit.
- The choice of normalisation decides whether the central mass correction enters through the card (route B) or live
  through a fixed massless denominator (route A). At the anchor these are the same prediction (MiNNLO ×
  massive/MiNNLO), and both give the same θ-derivatives. So route B is a legitimate reproduction of the *model*, but
  not of Arne's *card*.

Not checked here (needs AN-25-085): whether keeping `pdfMSHT20mb/mcrange` and `mb_up` alongside the HQ nuisances
double-counts the mass uncertainty.

---

## Findings

1. sigmaul afaf4b08 contains all of Arne's SCETlib physics for Stage 22–24 (MR39 HQ, gamma_nu_points, softplus as
   `np_model = tanh_2_softplus`). Only the `kMaxParams` 65 capacity and an optional in-RAM borrowed-buffer loader are
   missing. — (evidence: `git merge-base --is-ancestor bbe517f origin/autodiff-sigmaul`; `_build_registry`)
2. WRemnants main raises `KeyError` on any `hq_*` cache name (`params.rabbit_name`, called by `SCETlibADParamModel`
   and `cache_to_theorycorr.py`), so no HQ cache can be fitted or turned into a correction on main. — (evidence:
   `params.py:62-80`, `param_model.py:318`, `cache_to_theorycorr.py:456`)
3. AD registry on sigmaul: Stage 22 = 61, windows-only = 63, windows + matching scales (Stage 23 cache / Stage 24) = 65
   > 64. Rabbit freezes do not reduce it. — (evidence: `ad_context.cpp::_build_registry`; Arne's Stage 22 `names.npy`)
4. Arne's caches encode softplus in a setup key (`np_rapidity_softplus_s`) with `np_model = tanh_2` in the runcard,
   so they are not valid inputs for sigmaul's softplus. Any reproduction rebuilds the cache. — (evidence: Stage 22
   `cache.npz/setup.npy`)
5. Main refuses Arne's massless tanh_2 card against a tanh_2_softplus cache (`np_model` is a corr refuse key), and
   self-normalises anyway, so his fixed-massless-denominator route needs non-upstream code. — (evidence:
   `params.py:492`, `param_model.py:351`)
6. HQ mass effects and SCETlib QED ISR exclude each other on sigmaul (581d6846): an HQ fit is QED-off by
   construction. — (evidence: commit 581d6846, `ad_context.cpp` qed_kappa + HQ refusal)
7. A rabbit `--freezeParameters` does not change the cache's AD slot count. A runcard `[TNPs]` key does: every listed
   TNP is registered (`variations.py`). — (evidence: `variations.py:143`, `make_tnps`). Generalises: tell the
   orchestrator (knowledge candidate for `scetlib_ad_cache_validity.md` or the build notes).

---

## Open questions

- Is `tnp_b_qqDS` exactly inert for the Z at N3LL+NNLO with HQ on, so that dropping it from `[TNPs]` frees the 65th
  slot? Check its Jacobian column on a pilot cache.
- Arne's card keeps `pdfMSHT20mbrange/mcrange` and `mb_up` together with the massive SCETlib model and its HQ
  nuisances. Is the b/c mass uncertainty double counted? A physics question for Luca/Arne, not chased.
- Does !42 (κ_F polynomial below grids) bear on Stage 22's two documented mixed-HVP failures near a μF interpolation
  transition (`22_.../RESULTS.md`)? Not checked.
- Stage 24's MAIN has no saved covariance (Arne's wrapper crashed after minimisation), so there is no Stage 24
  reference σ(α_s) yet.
- Read access still missing for Stage 23 cache/conf/seed/fitresults, Stage 24 `data/`, and Arne's beam-grid root.
  They matter only for route A or a bitwise comparison.
