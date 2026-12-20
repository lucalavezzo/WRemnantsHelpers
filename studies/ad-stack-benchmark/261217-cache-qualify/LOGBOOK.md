---
title: Qualify the hq_btqt_s24_261215 merged cache vs live SCETlib
slug: 261217-cache-qualify
study: ad-stack-benchmark
status: done
created: 2026-12-17
updated: 2026-12-17
owner: study-worker
---

# Qualify the hq_btqt_s24_261215 merged cache vs live SCETlib

**Task:** Is the merged cache `hq_btqt_s24_261215` (770 bins, 65 AD params, Stage 24 physics) correct — does it reproduce live SCETlib — so it can be used for the benchmark fits?

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---

## START HERE (status as of 2026-12-17 08:00)

- **Answer:** YES, usable for the benchmark fits. The merged cache reproduces live SCETlib (same tree, same card,
  nodes frozen at the anchor) to ≤ 1.8e-14 in value and ≤ 1.7e-6 in dlnσ/dθ at the anchor, ≤ 9e-8 in value at a
  point displaced in all 12 HQ coordinates + NP + TNPs, and ≤ 2.6e-4 (PDF ≤ 5.2e-5) against fresh live runs at PDF
  member 1/57 and αs = 0.120, all inside the 1e-3 build target. Its central equals Arne's Stage 22/23 central on all
  770 bins to 1.8e-14. No bin hit the NNLS cap (!44); no bin can reach the !42 region.
- **Side finding (SCETlib, not the cache):** a native card change of the HQ window / matching-scale factor by f acts
  like AD θ = 2·log2 f, not log2 f (Result §5). Open question for SCETlib / Arne; no effect on the benchmark.
- **Next action:** none — task closed.
- **Blocking on:** nothing.
- **Running:** nothing (all live legs, the cache check and the probes have exited).

---

## Log

<!-- Newest first. What was tried, what happened, why — with an evidence path. -->

### 2026-12-17 07:00-08:00
- Native-vs-AD HQ probes (5 cheap bins, 5 threads each, minutes): native card FD at θ = ±0.1 (`verify/live_hq_fd_*.npz`,
  `verify/native_fd_hq.json`) gives exactly 2.0x the AD slope for hq_mum_b, hq_mum_c, hq_blend;
  `scripts/ad_theta_scan.py` (`verify/ad_theta_scan.npz`): AD θ = 2 reproduces the native factor-2 legs to 4 digits;
  `scripts/ad_theta_m2.py` (`logs/ad_theta_m2.log`): AD hq_mum_c = −2 is NaN on 4/5 bins, like native factor 0.5.
  `scripts/probe_central.py`: the native change does not move the AD central (θ = 0) and sets `hq.mum_factor` /
  the window once. Kernel (`ad_kernel.hpp` 1431, 1637-1649, 2981) and `ad_context.cpp` 483-485 apply the factor once.
  Not chased further (outside the question).

### 2026-12-17 04:50-07:30
- Live legs: the forward lowest-qT bin (|Y| 2-2.5, qT 0-0.5) took 3.6-4.4 h per leg (~22 core-h, ~4.5 effective
  cores per leg at node load 450-650); every other bin 10-30 s (bin 0: 25-32 min). anchor done 04:51 (4 h 06 min,
  2.4 GB peak), pdf57 05:09, pdf1 05:36, as120 05:43, hqcfg 06:05.
- **hqcfg leg = NaN on all 7 bins** (native card: b window x2 AND `charm_mass_mum_factor = 0.5`; X-Math
  "max_iterations" warnings). Split into single-coordinate native legs on the 5 cheap bins (`QUAL_HQ`, `run_leg.sh hq`,
  `verify/live_hq_<tag>.npz`): blend ±1, blend_c +1, mum_b +1, mum_c +1 finite; **mum_c −1 (factor 0.5) alone is NaN**.
  The AD route at hq_mum_c = −1 (frozen live and cache) is finite.
- Extra live leg on the two bins with the largest NNLS rule-fit residual (`QUAL_BINSET=nnls`,
  `verify/live_anchor_nnls.npz`): 2 bins in 6 min.
- Cache check: try 1 (8 threads) killed, it was going to take ~4 h in the 7-step FD ladder; try 2 (24 threads)
  crashed at the comparison of the NaN hqcfg leg (`logs/cache_check_try2_crash.log`, its evals kept as
  `verify/cache_check_evals_try2.npz`, identical code path for the evaluations); final run 32 threads, FD ladder
  1e-2/1e-3/1e-4 (`logs/cache_check.log`, `verify/cache_check.json`). Cache load 14-17 s, first value+Jacobian on 770
  bins 182 s at 32 threads (253 s at 24, 712 s at 8), then 15 s per point; the first point with κ_F ≠ 1 costs
  another ~150 s (FO muF polynomial); **peak RSS 186-195 GB** (`/usr/bin/time`).
- Arne's Stage 22 nominal cache prediction is readable
  (`22_hq_btqt_lattice_default_uncertainties/data/nominal_cache_prediction_bins.csv`; his Stage 23 = Stage 22 to
  2.1e-14 per his RESULTS.md) → compared on all 770 bins (`verify/vs_arne_stage22_central.json`).

### 2026-12-17 00:40-01:00
- Tools reused: in-house `qed-bprime-central/261109-bprime-cache-build/scripts/{live_reference,cache_verify}.py`
  (live = `xsec_backend.configure` + `sigma_binned_batch` per sub-piece; cache = `ScetlibADXsec`), extended with
  Arne's Stage 23 checks (`helpers/validate_full_replay.py`, `pilot_independent_reference.py`, readable): FD ladder
  on the cache's slopes/HVPs, HQ coordinates checked natively by changing the card (2^θ convention), fingerprint
  refusal. Arne's `tests/` and his ceph cache dir are unreadable (Permission denied); `data/cache_plan_ad65.json`
  is readable and holds his 770-bin grid.
- Env: `261216-chain-prep/scripts/env.sh` (v69 4d33086f, WRemnants-hq-names a60ae3ab, SCETlib tree
  `scetlib-s24-cache` 25579f9e read-only), `NTHR` caps BLAS/OMP/TF.
- Structure + NNLS diagnostics (`scripts/structure_rules.py` → `verify/structure.json`, `verify/structure_nnls.npz`):
  all pass (see Result §1); per-bin `resid`/`n_iter`/`capped` read from the rule blob (stored by `save_bin_rules`,
  skipped by `scetlib_cache._parse_rules`).
- Smoke of the live script on the high-qT bin: frozen re-evaluation bitwise, 22 s total.
- Launched 5 live legs (`scripts/run_leg.sh`, PIDs in `logs/live_pids.txt`, logs `logs/live_<leg>.log`): anchor 8
  threads, pdf1/pdf57/as120/hqcfg 6 each (32 total). **as120 relaunched**: first try resolved `charm_mass = auto` from
  CT18ZNNLO_as_0120 (m_c 1.3, c window [0.65, 2.6]), which is not what the cache's αs member is (a replay of the
  central calculation, m_c 1.4, with the member PDF); masses now pinned to 4.75/1.4.
- !42 analysis (code reading, Result §4).

---

## Result

**What kind of evidence this is.** A cache-level comparison, no fit. "Live" = SCETlib evaluated directly from the
runcard with WRemnants' `xsec_backend.configure` (the call `ScetlibADXsec` makes when it loads the cache), on the
cache's own tree (`scetlib-s24-cache` 25579f9e, v69) and card, via `sigma_binned_batch` per sub-piece; "cache" = the
merged npz loaded through `ScetlibADXsec` (WRemnants-hq-names a60ae3ab), the path the fits use. Two kinds of live
leg: **frozen** (nodes adapted once at the anchor and kept: isolates rule compression and merge; the cache is built on
anchor nodes too) and **fresh** (a new calculation adapted at the displaced point: adds node placement, whose scale
is the 1e-3 node-ladder target). dlnσ = (∂σ/∂θ)/σ per unit of the parameter. Columns `alphas`, `scale_x1..3`,
`scale_kappa_F` are **not comparable by construction** (the cache defines them through the αs member pair / muF
polynomial, the live AD route differently; same as in `qed-bprime-central/261109`): they are tested through the
αs fresh leg (value) and the internal FD check instead. The 29 `pdf_eig` columns have no live counterpart; members
1 and 57 test them through the value. Not tested: Arne's own cache (unreadable), a full-likelihood comparison, and
any bin beyond the 9 live reference bins for the live comparison (all 770 for the internal checks).

Reference bins (Q 60-120): (0) |Y| 0-0.15 × qT 0-0.5, (1) |Y| 2-2.5 × qT 0-0.5, (2) |Y| 0-0.15 × qT 1.5-2
(inside the c window, qT [0.7, 2.8]), (3) |Y| 0-0.15 × qT 4.5-5 (inside the b window, qT [2.375, 9.5]), (4) |Y|
1.8-2 × qT 8.5-9 (top of the b window), (5) |Y| 0.9-1.1 × qT 30-31, (6) |Y| 2-2.5 × qT 80-90; plus the two bins with
the largest NNLS rule-fit residual, |Y| 2-2.5 and 1.8-2 × qT 1-1.5. Bins 1, 2, 3, 5 are Arne's Stage 23 pilot bins.
Points: **A** anchor; **K** = all 12 HQ coordinates at ±0.5, λ2 0.42, λ2_ν 0.16, δλ2 0.01, tnp_gamma_nu and
tnp_b_qqV 0.5, κ_R 1.15; **W** = hq_blend +1, hq_mum_c −1; **pdf1/pdf57** = pdf_eig0/pdf_eig28 = +1 (live: LHAPDF
members 1/57); **as120** = alphas 0.120 (live: CT18ZNNLO_as_0120, αs(mZ) 0.120, masses pinned to the central 4.75/1.4,
because the cache's αs member replays the central calculation with the member PDF while `auto` would take m_c = 1.3
from the as_0120 set).

#### 1. Structure — all as expected (`verify/structure.json`)

770 bins, each once, in the runcard order (qT outer, |Y| inner) and bitwise equal to Arne's Stage 23 grid
(`cache_plan_ad65.json`); 65 names in exactly the expected registry order (αs, 8 NP, 10 TNP, κ_R, x1-x3, κ_F,
hq_mum_b/c, 8 HQ TNPs, hq_blend/_c, pdf_eig0-28); npz format 3 (= `scetlib_cache.FORMAT`), rule blob **v26**,
770 rules with keys equal to the bins, 60 members each (58 eig + αs pair), n_eig 29, has_as 1, has_muf 0, αs
centre 0.118 ± 0.002, rule anchor = npz anchor, git 25579f9e clean. Rule options: n_train 9, resid_target 1e-7,
max_iter_mult 10. The rule fingerprint (1992 bytes, sha256 4023…6fd) is checked by SCETlib at load: the cache loads
with the runcard, and a card with only `softplus_s` 0.02 → 0.03 is **refused** ("DIFFERS IN 1 FIELD:
tanh_2_softplus").

#### 2. Cache vs live — values and Jacobians (`verify/cache_check.json`, `logs/cache_check.log`)

| leg @ point | max \|cache/live − 1\| (bin) | max \|Δ dlnσ\|, comparable columns | max \|Δ dlnσ\|, HQ columns |
|---|---|---|---|
| frozen @ A | 1.8e-14 | 1.7e-6 (np_eff_lambda4, column 0.07: 2.4e-5 of it) | 1.3e-8 (hq_tnp_beam_b) |
| frozen @ K | 8.8e-8 (6) | 1.7e-6 (np_eff_lambda4) | 2.6e-8 (hq_blend_c) |
| frozen @ W | 2.5e-8 (3) | 5.2e-6 (hq_blend, column 1.4e-4) | 5.2e-6 (hq_blend) |
| frozen @ A, 2 worst-NNLS bins | 4.9e-15 | 1.0e-6 (np_eff_delta_lambda2, column 1.1) | — |
| frozen @ K, 2 worst-NNLS bins | 3.0e-8 | 1.1e-6 | — |
| fresh pdf1 (member 1) | 5.2e-5 (1) | 6.5e-5 (np_eff_delta_lambda2) | 6.5e-7 |
| fresh pdf57 (member 57) | 3.5e-5 (1) | 4.7e-5 (np_eff_delta_lambda2) | 4.1e-7 |
| fresh as120 | 2.6e-4 (1) | 7.3e-4 (np_eff_delta_lambda2, column 1.17: 6.2e-4 of it) | 4.5e-6 (hq_mum_c) |

Takeaway: on frozen nodes the cache **is** the live calculation (roundoff at A, ≤ 1e-7 in value and ≤ 5e-6 in
dlnσ anywhere tested, including W at one full unit of hq_blend/hq_mum_c). Every deviation of the fresh legs sits
in the forward lowest-qT bin (1), the bin where node placement matters most, and is ≤ 2.6e-4, i.e. inside the
1e-3 target (the same pattern as the QED B′ cache: 6.7e-5 at PDF member 1 in that bin). The sign convention is
confirmed: the cache at pdf_eig = −1 misses member 1 by 5.4e-3 / member 57 by 1.9e-2. The two bins with the largest
rule-fit residual (1.1e-5, see §4) replay live as well as any other.

#### 3. HVPs and internal finite differences

**HVPs vs live** (cache `hvp(A, d)` vs the central difference of the frozen live Jacobian, step 1e-3, 7 bins,
comparable columns): hq_blend 2.8e-8 of 2.6e-3 dlnσ; hq_blend_c 9.4e-9 of 3.4e-4; hq_mum_b 2.2e-9 of 1.7e-2;
hq_mum_c 8.1e-9 of 2.7e-2; hq_tnp_cs_b 3.7e-10 of 2.1e-3; np_eff_lambda2 3.4e-6 of 0.87; mixed (hq_blend + hq_mum_b
+ ½λ2 + ½tnp_gamma_nu) 1.7e-6 of 0.44. Slopes J·d agree with the live value differences to ≤ 2e-7.
**Internal FD on all 770 bins** (cache values vs cache J, cache J vs cache HVP; steps 1e-2/1e-3/1e-4; 12 HQ
coordinates, pdf_eig0, pdf_eig28, αs, a mixed direction): best slope error ≤ 2.1e-10 dlnσ, best HVP error ≤ 5.9e-8
dlnσ (mixed; columns up to 4.1). **Broad displacement** (K + αs +0.001, pdf_eig0..4 and eig28 ≠ 0, κ_F 1.3): all
770 values and Jacobians finite, none ≤ 0, σ/σ(A) − 1 ∈ [−5.6 %, +1.2 %].
Takeaway: first and second derivatives, including the new HQ and the mixed ones, are exact representations of the
calculation, as in Arne's Stage 23 qualification.

#### 4. The two open questions from the build

- **!44 (NNLS iteration cap): no bin hit the cap.** The rule blob stores per bin `resid`, `n_iter`, `capped`
  (written by `save_bin_rules`, skipped by `scetlib_cache._parse_rules`; read at their offsets,
  `verify/structure_nnls.npz`): capped = 0 for all 770; n_iter 824-9126 (median 3758); resid (max|residual|/max|b|)
  median 6.0e-8, max 1.1e-5, the largest in forward low-qT bins (|Y| ≥ 1.5, qT ≤ 2.5) that exit at n_iter = 200k+1,
  i.e. the solver's rate floor. Caveat: the floor's projection uses the remaining budget, which !44 shrinks
  (10 × live rows instead of all rows), so !44 can stop such bins earlier; the exit reason is not serialised. Its
  effect is bounded by measurement: the two worst bins replay live to 5e-15 (A) / 3e-8 (K) in value and 1e-6 in dlnσ.
- **!42 (κ_F/muF below the beam grid, αs freeze-out): not reachable with this card.** `lambda = 0.` makes
  `freeze_out_scale(μ) = μ` (no freeze-out region at all); `muf_min = 1.40` with the `collins_soper4` floor
  ((μ⁴ + μ_min⁴)^¼ ≥ μ_min) and the muF-variation compensation (`scales_eval`: floor muf_min/vary, times
  fo_muf ∝ vary) keeps muF ≥ 1.40 GeV at the anchor and at every κ_F, above the lowest knot of every beam grid
  (1.30 GeV for 137 kernels, 1.395 GeV for the PDF grid `f`). Code reading, not a run with and without !42; the
  margin to the PDF grid is 5 MeV.

#### 5. Native HQ card changes vs the AD coordinates (side finding, not a cache property)

A native card change (`bottom/charm_mass_mum_factor`, explicit `*_blend_lo/hi`) by a factor f, evaluated live,
behaves like the AD coordinate at **θ = 2·log2 f**, not at log2 f as Arne's convention (base·2^θ) and the kernel
comment ("scale μ_m by 2^θ") say:

| coordinate | native FD slope / AD slope (5 bins) | native f = 2 vs AD θ = 2 (5 bins) |
|---|---|---|
| hq_mum_b | 1.96-2.00 | identical to 4 digits (−1.778e-2 vs −1.779e-2 at qT 1.5-2) |
| hq_mum_c | 1.98-1.99 | identical (−1.602e-2) |
| hq_blend | 2.01-2.03 | identical (5.45e-4, 1.87e-4, 3.5e-5) |

and native `charm_mass_mum_factor = 0.5` is NaN on all bins exactly as AD hq_mum_c = −2 is (AD −1 is finite). The
kernel and `ad_context.cpp` apply the factor once, and the AD central stays at θ = 0 under the native change, so the
doubling sits somewhere outside the tape (per-node fill?); which side is "the factor-2 variation" was not determined.
For the cache this changes nothing (cache = live AD, §2); for the physics it decides whether a unit prior on
hq_mum_b/c and hq_blend/_c means a factor 2 or √2 (or the native path is wrong). Flagged as an open question.

#### 6. Size cross-check vs Arne

His Stage 23 tests and cache dir are unreadable (Permission denied), but his Stage 22 nominal cache prediction is
readable (`22_hq_btqt_lattice_default_uncertainties/data/nominal_cache_prediction_bins.csv`; his RESULTS.md: Stage 23
central = Stage 22 to 2.1e-14). Our cache at the anchor vs that, all 770 bins: **max |rel| 1.8e-14, median 1.2e-15**
(27 bitwise), total 0 (`verify/vs_arne_stage22_central.json`). Despite v69 vs v67, regenerated HQ beam grids and
!40/!41/!42/!44, the anchor prediction is the same to roundoff (consistent with §4: !42 cannot act here).

#### 7. Cost and memory (useful for L7/L8)

Cache load 13-17 s; first value+Jacobian on 770 bins 182 s at 32 threads (253 s at 24, 712 s at 8), then ~15 s per
point; the first point with κ_F ≠ 1 costs another ~150 s (FO muF polynomial). **Peak RSS 190-199 GB** at 24-32
threads (67 GB at 2 threads during the first evaluation), for a 536 MB file. Live: the forward lowest-qT bin costs
~22 core-h per fresh evaluation (3.6-4.4 h per leg on a node at load 450-650); every other bin seconds to 30 min.

**Physics read.** The cache holds the Stage 24 massive-quark collider calculation exactly as the live code computes
it: at the anchor it is the live calculation to roundoff, its HQ, NP, TNP and scale derivatives (first and second)
are exact on the anchor nodes, and moving to another PDF member or to αs = 0.120, where the cache replays anchor
nodes and a fresh calculation re-places them, costs at most 2.6e-4 in the forward lowest-qT bin, below the 1e-3
target and far below the data precision there. The anchor prediction is Arne's Stage 22/23 prediction to 1e-14, so
the benchmark starts from the same physics as his fits. The one physics question this raised is not about the cache:
the native meaning of the HQ window and matching-scale factors is off by a factor 2 in the exponent relative to the
AD coordinates (§5), which matters for interpreting hq_mum/hq_blend priors in Stage 24 (where hq_mum floats) but not
for timing or memory benchmarks.

---

## Findings

1. The merged `hq_btqt_s24_261215` cache reproduces live SCETlib on frozen nodes to roundoff at the anchor and ≤ 1e-7 /
   ≤ 5e-6 dlnσ off it; fresh-leg (PDF, αs) differences ≤ 2.6e-4. — (evidence: `verify/cache_check.json`)
2. The rule blob stores per-bin NNLS `resid`, `n_iter`, `capped` that no Python tool reads; `scripts/structure_rules.py`
   reads them. A cache-build diagnostic candidate for `knowledge/…/scetlib_ad_cache_condor_build.md`. — (evidence:
   `verify/structure.json`)
3. Native HQ card factor f ≡ AD θ = 2·log2 f (slopes ×2.00, values identical at f = 2 ↔ θ = 2, NaN at f = 0.5 ↔
   θ = −2). SCETlib-level; knowledge candidate once understood. — (evidence: `verify/native_fd_hq.json`,
   `verify/ad_theta_scan.npz`, `logs/ad_theta_m2.log`)
4. Our Stage 24 anchor central = Arne's Stage 22 central to 1.8e-14 on all 770 bins. — (evidence:
   `verify/vs_arne_stage22_central.json`)
5. Evaluating this 536 MB HQ cache peaks at ~190-199 GB RSS at 24-32 threads (67 GB at 2 threads): memory scales with
   threads; relevant for the benchmark memory column. — (evidence: `logs/cache_check.log`, `/usr/bin/time`)
6. For an αs-member live reference with `auto` masses, pin the masses: `auto` reads them from the member set
   (CT18ZNNLO_as_0120: m_c 1.3), while the cache replays the central masses. — (evidence: `logs/live_as120.log`
   history in Log)

---

## Open questions

- **Native vs AD HQ factor (§5):** which is the intended factor-2 variation — AD θ = 1 (kernel 2^θ) or the native
  card factor 2 (= AD θ = 2)? Where does the native path apply the factor a second time? Needs a non-AD native
  SCETlib reference (e.g. `scetlib-run-qT` with `bottom_mass_mum_factor = 2`) and the comparison on Arne's tree
  (bbe517f), whose independent pilot check assumed native = AD θ. Matters for Stage 24 priors on hq_mum/hq_blend.
- Native `charm_mass_mum_factor = 0.5` (≡ AD hq_mum_c = −2) gives NaN: a hard edge of the calculation (μ_m,c ≈ 0.35
  GeV if the factor is effectively squared); a fit letting hq_mum_c reach −2 would hit it.
- !42: verified by code reading only (muF ≥ 1.40 GeV vs lowest knot 1.395 GeV); a run without !42 was not done.
- Memory scaling with threads (67 GB at 2, ~190 GB at 32) was not characterised further; L7 should record it.
