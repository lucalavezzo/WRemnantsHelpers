---
title: Stage 24 cache build prep (runcard, tree, condor plan)
slug: 261215-cache-build
study: ad-stack-benchmark
status: done
created: 2026-12-15
updated: 2026-12-15
owner: study-worker
---

# Stage 24 cache build prep (runcard, tree, condor plan)

**Task:** What runcard, SCETlib build tree and condor plan give a ready-to-launch 770-bin SCETlib-AD cache with Stage 24 physics (bT_qT massive N3LL+NNLO, 8 HQ TNPs + hq_blend* + hq_mum_*, 65 AD params, softplus s=0.02, QED off), to start as soon as the kMaxParams MR (L2) exists? (phase 1: prep only, no production)

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---

## START HERE

> **Closed 2026-12-20 (orchestrator):** the cache was merged 12-17 00:39 (`merged/hq_btqt_s24_261215.npz`, 536 MB) and qualified (`../261217-cache-qualify`). The text below is the state at hand-back (12-15).
 (status as of 2026-12-15 18:00)

- **Answer:** production build of the 770-bin Stage 24 cache `hq_btqt_s24_261215` is **running**: runcard
  [runcard.conf](runcard.conf) (65 AD parameters, confirmed by the smoke shard), tree
  `/work/submit/lavezzo/alphaS/scetlib-s24-cache` @ **25579f9e** (afaf4b08 + !40 !41 !42 !44 + local capacity patch
  kMaxParams=65), 18/18 fast ctests pass, 1-bin 65-parameter smoke run passed.
- **Next action:** watch `status` for "neither done nor queued" beyond the 11 local jobs (vanished jobs, pitfall 9);
  rebuild any dead condor job locally (`scripts/local_build.sh`, ~20-30 min at 16 threads); when 231/231 shards are
  in, merge (commands in Result §4), then qualify (shard replay + live-SCETlib spot check).
- **Blocking on:** nothing.
- **Running:**
  - condor cluster **4049326**, 220 jobs (all qT >= 0.5 GeV), run dir
    `/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches/hq_btqt_s24_261215/`
    (logs: [logs/condor_out](logs/condor_out), symlink). All idle at submit; NB the account already had ~8000 idle
    jobs of other work queued, which shares our user priority.
  - 11 local qT [0, 0.5] builds on submit82, `nice 5`, PIDs 546677-546687 (list with bins/threads:
    [logs/local_pids.txt](logs/local_pids.txt)); logs `logs/local/<job>.log`. 8 threads each, job0210 (|Y| 2-2.5)
    at 48: 128 threads total.
  - **Do NOT `resubmit`** while the local builds run: `status` lists the 11 local jobs as "missing" (pitfall 10).
  - ETA: ~1-1.5 days (Result §3), set by the qT [0, 0.5] local bins and by condor matching.

---

## Log

### 2026-12-15 (launch)
- ctest `-L fast`: **18/18 passed** (615 s; incl. `validate_gradients`, `cache_regression`, `hq_kernel_n3ll`,
  `hq_selection`, `hq_hybrid`, `hq_vfns`, `np_softplus`, `scale_gradients`) — `logs/ctest_fast.log`.
- Smoke test **passed** (exit 0, 12 min 40 s wall incl. 7.8 min one-off HQ beam-grid generation): registry printed
  **65 differentiable parameters** (alphas, 4 np_eff, 4 np_gnu, 10 tnp, 5 scales, hq_mum_b/c, 8 hq_tnp, hq_blend,
  hq_blend_c, 29 pdf_eig); shard `names` has 65 entries, `n_eig` 29, `has_as` 1, `has_muf` 0 (muF polynomial, as
  every sigmaul cache), 0.5 MB. Stages at 32 threads: node set 0.1 min (221 nodes), rules 0.4 min (worst training
  residual 2.9e-7), resummed members 2.0 min, FO members 0.3 min, cross terms 1.7 min. Peak RSS 4.8 GB.
  — `logs/smoke_b9.log`, `/ceph/.../scetlib_caches/hq_btqt_s24_smoke/shards/smoke_b9.npz`.
- First dry-run resolved the driver's default image `latest` to `.flat/67/676c1d45…`, which is NOT v69
  (`.flat/4d/4d33086f…`, what the tree was compiled in). Deleted the dry-run files (kept the content-addressed
  tarball), redid it with `--image` = the v69 flat path. Tarball 621 MB (CT18ZNNLO + 2 αs sets, HQ grids included),
  sha256 ebb85c07….
- Submitted: 231-job plan (44 single-bin qT < 2 jobs at 4 cpus / 40 h, the rest <= 4 bins at 4 cpus / 24 h,
  10000 MB), removed the 11 qT [0, 0.5] jobs from the queue file (`local_jobs.txt`; full list kept as
  `jobs_submit_*.txt.all231`), `condor_submit` -> **cluster 4049326, 220 jobs** (`logs/submit.log`).
- Launched the 11 local qT [0, 0.5] builds (`scripts/launch_local.sh` -> `scripts/local_build.sh`, the condor job's
  exact `prepare_cache.py --bins LO:HI --n-train 9` with only `--threads` different), 8 threads each, job0210 at 48.
  User threads 3.5k -> 13.7k after launch (ceiling 32768).

### 2026-12-15
- **Plan change (coordinator, from Luca):** L2 (kMaxParams MR) cancelled. Apply the capacity change as a LOCAL
  commit in the cache tree, check it builds + sanity tests + a 65-parameter 1-bin smoke run, then launch
  production right away (lowest-qT bins locally at <=128 threads total, rest on condor).
- Tree `/work/submit/lavezzo/alphaS/scetlib-s24-cache` (git worktree of `scetlib-cms`, branch `s24-cache-build`):
  origin/autodiff-sigmaul afaf4b08 + `--no-ff` merges of !40 `fix-clang-quadmath-and-gtests` (71a54515),
  !41 `fix-ad-cache-and-api-bugs` (f108e24d), !42 `fix-kappaF-below-grid` (295e7316), !44 `sigmaul-rule-build-opt`
  (ed04abce). **No conflicts.** All four MR branches are based on 241f3222.
- Capacity patch: local commit **25579f9e** "local capacity patch, not upstream": `kMaxParams` 64 -> 65 in
  `ad_data.hpp`; in `ad_derivs_clad.cpp` the five `*_h64` wrappers -> `*_h65`, `"p[0:63]"` -> `"p[0:64]"` (5 clad
  Hessian ranges), the four `static_assert(kMaxParams == 65)`, `s_h64`/`s_hess64` renamed. All buffers are sized
  `kMaxParams` / `kMaxParams*kMaxParams`, so they follow. Same content as Arne's `ad_capacity_65.patch` (which does
  not apply textually to afaf4b08). Patch: [ad_capacity_65_local.patch](ad_capacity_65_local.patch).
- Built in v69 with `workflows/scetlibCacheCondor.sh build` (SCETLIB_CONDOR_SRC = the tree, CLAD_INSTALL reused
  from `scetlib-cms/.work/clad-install`, same clad pin 405bfe86), exit 0 (`logs/build_tree.log`).
- `ctest -L fast` (18 tests incl. cache regression, hq_kernel_n3ll, hq_selection, hq_hybrid, np_softplus) running:
  `logs/ctest_fast.log`.
- Runcard check: every key of Arne's `base.conf` grepped (`git grep -i -w`) over prod/ py/ src/ include/ examples/
  on the tree and on Arne's pin bbe517f. Eight keys are read by neither: `fo_order2_helicity`, `kpc`,
  `heavy_quark_undamped_first_order` (dropped), `massive_matching`, `matched_variations`, `ratio_matching`,
  `ratio_transition_points`, `ratio_prescription` (kept, so production uses the smoke-tested file).
- !44 read: with an explicit `--n-train 9` (our wrapper and Arne both pass it) its n_train change is moot. The rest
  removes structurally zero rows (inert pdf_eig rows during the nominal rule fit; all-zero rows before the member SVD)
  and reuses FO column 0 for the nominal restore. Zero rows do not change a least-squares/NNLS solution, so the
  expected effect is roundoff; ONE way it can do more: the NNLS iteration cap is `max_iter_mult * nrow_live` instead
  of `* nrow`, so a bin that hits the cap stops earlier. Not measured (flag only).
- Smoke test started 17:38: bin 9 (Q 60-120, |Y| 0-0.15, qT 4.5-5), 32 threads, full members (`--pdf-eig` default
  = 29 pairs, as-pair auto, muF), `--n-train 9`; `logs/smoke_b9.log`, run dir
  `/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_caches/hq_btqt_s24_smoke/`.
  It first generates the HQ beam-function grids (`CT18ZNNLO_pT_HQ_*`, 56 members, ~3.5 min each): our reference
  grid tree had none. They are written THROUGH the per-set symlink into
  `/work/submit/lavezzo/alphaS/scetlib-cms/share/scetlib/beamfunc/` (additive new files; the condor tarball then
  dereferences them).
- Read Arne's Stage 23 records (`codex-scetlib-ad/.../23_hq_btqt_matching_windows/`): plan `cache_plan_ad65.json`
  (n_train 9, n_train_var 3, 29 eig, as pair 0116/0120, precision 1e-3, 256 threads), per-chunk observations
  (elapsed, cross-term stage time) -> cost table in Result §3.

---

## Result

**What kind of evidence this is.** A build record, not a physics validation. The tree builds, its fast test suite
passes, and a full-member 65-parameter shard of one bin was produced; nothing here compares the cache against
live SCETlib or against Arne's cache (his Stage 23 cache is unreadable for us, and the trees differ, §2). Cost
numbers for the full build are extrapolated from Arne's Stage 23 records (submit82, 256 threads, v67) and our
past condor builds, and the knowledge notes warn that such extrapolations have been off by 3-12x before.

### 1. Runcard: [runcard.conf](runcard.conf)

A key-by-key port of Arne's resolved Stage 23 `base.conf`. Every key was checked against the tree and against
Arne's SCETlib pin bbe517f. The settings that define the physics:

| block | setting | value |
|---|---|---|
| orders | `run_order` / `fixed_order` / `alphas_order` | n3ll / nnlo / n3ll, `calculation_piece = matched`, `fo_order2_analytic` + adaptive (target 1e-3) |
| scales | profile `slope`, transitions [0.2, 0.6, 1.0], `muf_min 1.40`, `diff_scales` implied (5 scale params registered) | as Arne |
| heavy quarks | b and c mass effects on, `regime combined`, `heavy_quark_selection = bT_qT`, `heavy_quark_kernel_order = n3ll`, `heavy_quark_nuisances = yes`, **`heavy_quark_blend_nuisances = yes`**, **`heavy_quark_mum_nuisances = yes`**, MSbar αs decoupling (4.183 / 1.273), masses `auto` (m_b 4.75, m_c 1.4 from CT18Z) | as Arne |
| NP | `np_model = tanh_2_softplus`, `softplus_s = 0.02`, `np_model_nu = tanh_2`; anchor λ2 0.4, δλ2 0, λ4 0.4, λ∞ 1, λ2_ν 0.15, λ4_ν 0, λ∞_ν 2, b0/bmax_ν 1 | softplus form differs in mechanism from Arne (below) |
| TNPs | the 10 standard (γ_cusp, γ_μq, γ_ν, s, h_qqV level0; b_qqV, b_qqbarV, b_qqS, b_qqDS, b_qg relative) | as Arne |
| PDF | CT18ZNNLO member 0, αs(mZ) 0.118 | as Arne |
| integration | `target_precision_rel = 1e-3`, `target_precision_abs = 0` | as Arne; **10x looser than our standard (1e-4 / 1e-8)** |
| grid | Q [60, 120] × 11 |Y| bins to 2.5 × 70 qT bins to 100 GeV = 770 | as Arne |
| QED | `qed_isr = off` | required: HQ and SCETlib QED exclude each other on sigmaul |
| build flags (not in the card) | `--n-train 9`, `n_train_var` 3, default members = 29 eig pairs + αs pair (0116/0120) + muF polynomial | as Arne (60 members) |

**Differences from Arne's Stage 23 (and why):**
1. `np_model = tanh_2_softplus` + `softplus_s = 0.02` in the card instead of `np_model = tanh_2` plus his runtime setup
   key. Same function (the !48 merged form: affine (λ2, δλ2) slots, anchor c = 0.4), but now in the rule fingerprint
   (rules v26). Only his z < −650 long-double tail branch is absent (`261215-repro-gap` §1).
2. Dropped `fo_order2_helicity`, `kpc`, `heavy_quark_undamped_first_order`: read neither by the tree nor by bbe517f.
   Five more unread keys (`massive_matching`, `matched_variations`, `ratio_matching`, `ratio_transition_points`,
   `ratio_prescription`) are kept so that production uses the smoke-tested file. No physics effect either way.
3. Code, not card: afaf4b08 + !40/!41/!42/!44 + capacity patch vs his bbe517f + `stage22_scetlib.patch` + capacity.
   !42 changes the κF/muF polynomial below the beam grids and in the αs freeze-out, so where those regions are
   reached our numbers can differ from his (not checked for the HQ card). !44 should be roundoff (§2).
4. Image v69 / LLVM 23 vs his v67 / LLVM 22.1.6 (same clad 405bfe86).
5. Beam grids: the HQ grids (`*_pT_HQ_*`, 12 kinds × 58 members) were generated by this tree today; his (1.89 GiB) are
   unreadable. Self-consistent, but not bitwise his.
6. Build layout: condor (4-cpu jobs of ≤ 4 bins in one |Y| row) + 11 local bins, vs his 8 sequential 256-thread
   chunks. Data-irrelevant if shards stay reproducible across thread counts (true on 683c31a, not re-checked here).

**Difference from OUR standard (flagged, per the settled decision we follow Arne):** precision 1e-3 / abs 0 instead
of 1e-4 / 1e-8; QED off instead of the B′ nominal; NP anchor FranksVals instead of the `np_model_defaults.md`
centrals (λ2_ν 0.1345, λ2 0.0969, δλ2 −0.0079, λ4 0.00027). Why the FranksVals anchor: (a) it is Arne's, so caches
compare point for point; (b) the softplus map is built around c = 0.4, and at λ2 = 0.4, δλ2 = 0 softplus equals
the quadratic form exactly, so the central of the cache is the tanh_2 FranksVals central; (c) the NP λ float in the
fit, so the anchor sets only where the rules are trained. Consequence for the chain: the theory correction from
this cache has a FranksVals central; `cache_to_theorycorr.py` on main uses FranksValsVars variation points, which
the AD card excludes anyway.

### 2. Cache-building tree

`/work/submit/lavezzo/alphaS/scetlib-s24-cache` (worktree of `scetlib-cms`, branch `s24-cache-build`, HEAD
**25579f9e**):

| commit | content |
|---|---|
| afaf4b08 | origin/autodiff-sigmaul (softplus !48 merged) |
| 71a54515 | merge !40 `fix-clang-quadmath-and-gtests` |
| f108e24d | merge !41 `fix-ad-cache-and-api-bugs` |
| 295e7316 | merge !42 `fix-kappaF-below-grid` |
| ed04abce | merge !44 `sigmaul-rule-build-opt` |
| **25579f9e** | **local capacity patch, not upstream**: kMaxParams 65, clad Hessian ranges `p[0:64]`, `*_h65` wrappers, 4 static_asserts ([ad_capacity_65_local.patch](ad_capacity_65_local.patch)) |

No merge conflicts. Built in v69 (`logs/build_tree.log`); `ctest -L fast` 18/18 pass.

- **Does !42 change cache content?** Yes where it acts: it changes ∂/∂κF (and the muF-varied values) only where muF
  falls below the beam-grid minimum or in the αs freeze-out region. It is a fix and is in the tree, so the cache
  carries its numbers; whether the HQ card reaches those regions was not checked.
- **Does !44 change numbers beyond roundoff?** Not by design, with our explicit `--n-train 9`: its n_train default
  change (which moved the regression cache's derivatives by up to 1.15e-4) does not apply, and dropping structurally
  zero rows from the NNLS/SVD leaves the least-squares solution unchanged. **One caveat:** the NNLS iteration cap
  becomes `max_iter_mult × (live rows)` instead of `× (all rows)`, so a bin whose rule fit hits the cap would stop
  earlier than without !44. Not measured; a rule-fit residual report per bin would show it.

### 3. Cost

**Measured, smoke bin** (qT 4.5-5, |Y| 0-0.15, 32 threads, 65 params, 60 members): 4.6 min of stages ≈ 2.8 core-h,
peak RSS 4.8 GB, shard 0.5 MB. Arne's high-qT chunks give the same per-bin cost (~39 s/bin at 256 threads ≈ 2.8
core-h).

**Arne's Stage 23 build** (65 params, same card, 256 threads, his bin order is qT-major with |Y| innermost, so a chunk boundary can fall inside a qT row; qT ranges approximate):

| chunk | bins | qT range | wall | of which cross terms |
|---|---:|---|---:|---:|
| pilot (bins incl. |Y| 2-2.5 × qT 0-0.5) | 4 | mixed | 5.06 h | — |
| 0-64 | 62 | 0-3 (10 of the 11 qT [0, 0.5] bins) | **9.40 h** | 7.46 h |
| 64-128 | 63 | 2.5-6 | 1.00 h | 0.44 h |
| 128-192 | 64 | 5.5-9 | 0.94 h | 0.34 h |
| 192-320 | 128 | 8.5-15 | 1.45 h | 0.56 h |
| 320-448 | 128 | 14.5-26 | 1.40 h | 0.52 h |
| 448-576 | 127 | 25-38 | 1.52 h | 0.57 h |
| 576-704 | 128 | 37-60 | 0.85 h | 0.41 h |
| 704-770 | 66 | 58-100 | 0.51 h | 0.23 h |

Takeaway: the lowest-qT bins dominate (as in every past build), and in the HQ build it is the exact quadratic form
(cross terms) of qT < 3 that costs: 7.5 h at 256 threads.

**Estimate for this build** (extrapolation, not a measurement):
- Condor, qT ≥ 2 (176 four-bin jobs): ~11 core-h per job → ~3 h at 4 cpus on a typical host, 2.5-5x on slow hosts:
  done within ~0.5 day of matching (24 h MaxRuntime).
- Condor, qT 0.5-2 (33 single-bin jobs, 40 h MaxRuntime): unknown for HQ; massless QED took 1-6 h. Expect several h,
  the riskiest part on condor.
- Local qT [0, 0.5] (11 bins): at most ~2400 core-h for Arne's whole 0-64 chunk, i.e. ≲ 200 core-h per qT [0, 0.5]
  bin if they carry most of it → ~1 day at 8 threads if it scaled perfectly; past builds were 3.6-5.7 h per bin at
  16 threads (massless+QED). Realistic **10-30 h**; job0210 (|Y| 2-2.5) at 48 threads likely the last.
- **Overall ETA ~1-1.5 days**, then merge (minutes: Arne's merge of the same-size cache took 43 s and gave 536 MB;
  memory a few GB, no `mem_gate` needed) and qualification.

### 4. Commands (launched; the rest for later)

```bash
# already run (host shell, WRemnantsHelpers):
export CACHE_RUN_BASE=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches
export SCETLIB_CONDOR_SRC=/work/submit/lavezzo/alphaS/scetlib-s24-cache
workflows/scetlibCacheCondor.sh submit hq_btqt_s24_261215 -c studies/ad-stack-benchmark/261215-cache-build/runcard.conf \
    --image /cvmfs/unpacked.cern.ch/.flat/4d/4d33086f951eda0d37de07e435ecc5652a376166f9c418bac4ebfd162c83aa8d \
    --runtime 86400 --memory-mb 10000 --long-memory-mb 10000 --dry-run
#   -> removed the 11 qT[0,0.5] lines from jobs_submit_*.txt (local_jobs.txt), then in the run dir:
condor_submit condor_submit.submit                                   # cluster 4049326
studies/ad-stack-benchmark/261215-cache-build/scripts/launch_local.sh   # 11 local bins

# watch (same two exports):
workflows/scetlibCacheCondor.sh status hq_btqt_s24_261215   # 11 "missing" = the local ones; anything else -> local rebuild
# rescue a dead/vanished condor job locally (never `resubmit` with local bins outstanding):
setsid nice -n 5 studies/ad-stack-benchmark/261215-cache-build/scripts/local_build.sh <jobNNNN_bLO-HI> <LO> <HI> 16 \
    $CACHE_RUN_BASE/hq_btqt_s24_261215 > studies/ad-stack-benchmark/261215-cache-build/logs/local/<job>.log 2>&1 &
# merge when 231/231 (enters the v69 container; small cache, --check is cheap):
SING_IMAGE=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69 \
    workflows/scetlibCacheCondor.sh merge hq_btqt_s24_261215 --check 3
#   -> $CACHE_RUN_BASE/hq_btqt_s24_261215/merged/hq_btqt_s24_261215.npz + .conf
```

**Physics read.** The cache will hold Arne Reimers's Stage 23/24 collider model as it now lives upstream: massive b
and c quarks matched in b_T space (`bT_qT`, n3ll kernel) with 12 HQ coordinates (8 TNPs, the two transition-window
blends, the two matching-scale variations), the all-rapidity softplus TMD in its merged form, and no SCETlib QED. It
is the input Stage 24 needs, where Arne's own Stage 23 cache froze `hq_mum_*` only in the fit. Its central equals
the tanh_2 FranksVals prediction with massive quarks. It is not bitwise Arne's cache (code, compiler and beam grids
differ, §1 items 3-5), so Arne's NLLs are a cross-check of size, not of digits. Its accuracy target is Arne's 1e-3,
10x looser than our massless production caches; for a speed/memory benchmark that is the right choice, but it
should not be quoted as a production-precision cache without a precision check.

---

## Findings

1. Arne's `ad_capacity_65.patch` content ports to afaf4b08 + !40/!41/!42/!44 as a 2-file sed-level change
   (kMaxParams; five `_h64` wrappers, five clad ranges, four static_asserts); it builds in v69 and passes the
   18 fast ctests. — (evidence: [ad_capacity_65_local.patch](ad_capacity_65_local.patch), `logs/ctest_fast.log`)
2. The Stage 24 runcard registers exactly 65 AD parameters on sigmaul with `--pdf-eig 29`. — (evidence:
   `logs/smoke_b9.log`, smoke shard `names`)
3. The first HQ build in a tree generates 12 kinds of `*_pT_HQ_*` beam-function grids (56 members, 7.8 min at 32
   threads) and, through the per-set beamfunc symlinks, writes them into the REFERENCE tree
   `/work/submit/lavezzo/alphaS/scetlib-cms/share/scetlib/beamfunc/` (now 1.5 GB). Additive and reusable, but the
   "reference grids are read-only" assumption of `scetlib_ad_cache_build_parallelism.md` does not hold for a new
   grid KIND within an existing set. Knowledge candidate. — (evidence: `logs/smoke_b9.log`)
4. The condor driver's default image `wmassdevrolling:latest` now resolves to `.flat/67/676c1d45…`, not v69
   (`.flat/4d/4d33086f…`): a submit without `--image` would run a v69-compiled extension in a different image.
   Our wrapper sets SING_IMAGE for build/merge only, not for `submit`. Knowledge/wrapper candidate. — (evidence:
   `logs/submit_dryrun.log` history in Log)
5. Arne's resolved runcard carries 8 keys no SCETlib reads (on sigmaul or his pin). — (evidence: Log, key grep)
6. HQ shards are ~0.5 MB/bin (vs ~20 MB compressed for massless QED caches): the merge is a non-issue for memory.
   — (evidence: smoke shard; Arne's 536 MB merged archive)

---

## Open questions

- Does the HQ card reach the below-grid / freeze-out muF regions where !42 changes numbers? (affects comparability
  with Arne, not the correctness of our cache)
- Does any bin's NNLS rule fit hit the iteration cap, where !44's `nrow_live`-scaled cap could stop earlier?
- Shard data-reproducibility across thread counts was shown on 683c31a only; re-check on this tree with one local vs
  condor shard if bitwise reproducibility matters.
- The cache is untested against live SCETlib: qualification after the merge (anchor + displaced point + PDF member 1
  on a few bins incl. qT [0, 0.5] and |Y| 2-2.5), as in `qed-bprime-central/261109-bprime-cache-build`.
- The account had ~8000 idle condor jobs of other work at submit time; they share our user priority and may slow
  matching.
