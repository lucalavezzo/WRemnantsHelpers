---
title: Inventory of the open SCETlib-AD / rabbit / WRemnants performance changes
slug: 261215-component-inventory
study: ad-stack-benchmark
status: done        # active | done | paused | abandoned
created: 2026-12-15
updated: 2026-12-15
owner: study-worker
---

# Inventory of the open SCETlib-AD / rabbit / WRemnants performance changes

**Task:** Which of our open changes affect SCETlib-AD cache-build or fit performance (time, CPU, memory), how do
they depend on and conflict with each other, and in what order can they be stacked on SCETlib `autodiff-sigmaul`
(afaf4b08) + WRemnants `main` (cccade8b) + our production rabbit for a benchmark?

Read-only scoping: no builds, no fits, nothing pushed or commented.

---

## START HERE (status as of 2026-12-15)

- **Answer:** the performance stack is SCETlib !42→!49, !46 (+ local `hvp-fo-memo`), !43→!47, !44 (cache build
  only); rabbit #250 + #251 (on #244); WRemnants #806. All of it merges textually clean onto afaf4b08 / rabbit
  `main`, nothing changes the rule format (v26 caches stay valid), and the only number-changing pieces are !42
  (below-grid / freeze-out κF only), !44 (cache content, ~1e-4 off-anchor HVP) and Gauss-Newton (path, second
  minimum). !45, !22 and bendavid's `hq-matching-improvements` are physics, conflict with sigmaul, and stay out.
  Proposed order, matrix and the 7 decisions for Luca are in `## Result`.
- **Next action:** none — task closed. Orchestrator: take the "Decisions for Luca" list to Luca.
- **Blocking on:** nothing
- **Running:** nothing

---

## Log

### 2026-12-15
- Listed open MRs on `scetlib/contrib/scetlib-cms` with the GitLab API (descriptions, pipelines, approvals,
  discussions): !49 !47 !46 !45 !44 !43 !42 !41 !40 !22 open; all pipelines green except !22 (failed). No human
  review notes and no approvals on any of them; no reviewers assigned. !48 (softplus) merged = afaf4b08.
- `git fetch origin` + `refs/merge-requests/*/head:refs/remotes/mr/*` in `/work/submit/lavezzo/alphaS/scetlib-cms`
  (refs only; working tree untouched, it is still 3 behind origin). All MRs except !22 branch from 241f3222, i.e.
  3 commits behind afaf4b08 (the softplus merge).
- Conflicts by `git merge-tree --write-tree` (in-memory, no working-tree change): each MR onto afaf4b08, every pair
  (after merging each onto afaf4b08), and the cumulative stack. Results in `## Result`. Also checked the local,
  unpushed branch `hvp-fo-memo-on46` (optimization session, `261215-hvp-cost-next`) and bendavid's
  `origin/hq-matching-improvements` (64 commits, no MR, contains !45).
- Rule-format check: `kRuleVersion` = 26 on afaf4b08 (`kRuleVersionSoftplus`). None of !40-!44, !46, !47, !49 or
  `hvp-fo-memo` touches `kRuleVersion`/`GlobalData*`. !45 introduces `kRuleVersionHqPrimary2 = 26`,
  `kRuleVersionHqThr = 27` and !22 `kRuleVersionUndamped = 27`, `kRuleVersionProfileSelection = 29`: both collide
  with the softplus v26 that is now on sigmaul (the textual conflict in `ad_data.hpp`/`DrellYanAD.cpp` is that).
- Arne's `ad_capacity_65.patch` (Stage 23, kMaxParams 64→65) does not apply (`git apply --cached --check` on a
  scratch index) to afaf4b08 itself, nor to !44/!46/!49/`hvp-fo-memo-on46`: hunk at `src/qT/ad/ad_derivs_clad.cpp:103`.
  That file is also edited by !46 and `hvp-fo-memo`. (Reproducing his config is `261215-repro-gap`'s question.)
- rabbit (`/home/submit/lavezzo/alphaS/WRemnants/rabbit`, refs only: `git fetch origin refs/pull/*/head`): ours
  open = #250 (ready, CI green, base main cc42af6), #251 (draft, stacked on #244). #194/#195/#196 merged 2026-10-19/20,
  so they are already in the production pin fdb007ca (#231). davidwalter2: #244 < #246 < #247 < #249 (linear stack,
  all approved, CI green). rabbit main is 31 commits past fdb007ca, including #243 (postfit / global-impacts /
  preconditioner speed-ups) and #248 (global-impacts fix). Conflicts: #250 × #247/#249 in `rabbit/parsing.py`
  only (adjacent argparse blocks, `--minimizerParamModelCurvature` vs `--gnWarmStart`); #250 × #244, #250 × #251,
  #251 × #249: clean; main ⊕ #244 ⊕ #251 ⊕ #250 clean.
- WRemnants (`/home/submit/lavezzo/alphaS/WRemnants`, `git fetch upstream`): only open PR of ours / touching
  `scetlib_ad` is #806 (head d8f3a93c, marked ready, CI all green, approved by davidwalter2, comments from
  bendavid answered). Based 10 commits behind main cccade8b; conflicts with main only in `.github/workflows/main.yml`
  (CI test registration next to #807's). `main`'s rabbit submodule = fdb007ca. `main` has only `SCETlibADParamModel`
  (no heavy-quark subclass, no `NPAllYDomainConstraints`). Other open WRemnants PRs (#803 histmaker hot paths, …)
  do not touch the AD cache or fit.
- Read the prior measurements (not redone): `ad-fit-speed` Findings 1-7 and task START HEREs; `scetlib-replay-structure`
  task START HEREs (`261215-call-cost-anatomy`, `261215-hvp-cost-next`); MR descriptions of !43/!46/!49.

---

## Result

**What kind of evidence this is.** A read-only inventory: states and conflicts come from the GitLab/GitHub APIs and
from `git merge-tree` on the branch heads as of 2026-12-15 ~20:00 UTC. "Clean" means *textually* clean; no
combination has been compiled or run. Every speed number below is quoted from an earlier task or MR, and nearly all
were measured on the **legacy** production cache (`pdf62_y35_260921`, tree f1780aa, v67, massless, 1050 bins, LADB
card) through ports of the MRs, or on a 9-bin small cache. None was measured on a heavy-quark (`bT_qT`) cache or on
Arne's card, which is the benchmark's configuration. Cross-run wall times on the shared node are unreliable
(load 450-950); the numbers marked "same process" are the trustworthy ones.

Names used below: **GN** = Gauss-Newton minimisation, i.e. SCETlib's own second derivative Σ u_n ∂²σ_n set to zero
*inside minimisations only*, gradient and every reported Hessian exact (rabbit #250 + WRemnants #806). **HVP** =
one Hessian-vector product through the SCETlib rule replay. **v+g** = one value+gradient replay. **LADB** = the
legacy NOLAT CT18Z reference fit of `ad-fit-speed`.

### Component table

Phases: **B** cache build, **V** rule replay value+grad, **H** HVPs inside the minimiser, **P** post-fit dense
Hessian (covariance), **I** impacts, **S** saturated sub-fit, **M** memory.

| component | what it changes | phase | already measured (source) | base / depends on | state | cache format / rebuild | numbers | toggle |
|---|---|---|---|---|---|---|---|---|
| **scetlib !42** (dwalter) fix-kappaF-below-grid | κF muF polynomial in ln q(freeze-out), below-grid pseudo-cells, `muf_vary_factor`, uncached paths on the same polynomial | none (correctness); prerequisite of !49 | — | 241f322 | ready, CI green, no review | no format change; regression caches unchanged | changes ∂/∂κF only where muF < grid min or in the αs freeze-out; 92 non-cache regression entries move. Our cards `muf_min = 1.40` do not go below the grids (per !49) — HQ card unverified | build |
| **scetlib !49** (ours) muf-shared-fits-on42 | member-row muF fits stored once per (x, cell), shared across sites/bins, never refit on step-back | V, M (and H after scale steps) | production legacy port, same process: RSS 308 → 192-205 GB; v+g after a scale step 34 → 4.6 s, step back 34 → 2.2 s; stock fit v+g time 3282 → 449 s over the same 78 calls, peak RSS 332 → 255 GB; GN fit 331 → 230 GB. Every loss/cov/impact identical (`scetlib-replay-structure/261215-call-cost-anatomy`) | **on !42** (targets `fix-kappaF-below-grid`) | draft, CI green | none | **bitwise** (tested both modes in one process, incl. below-grid) | **runtime**: `SCETLIB_MUF_SHARED=0` / `set_muf_member_shared` |
| **scetlib !46** (ours) member-block-custom-derivative | PDF-member blend off the clad tape (hand-written pullback/pushforward/HVP) + loop over active conv kinds only | V, H, P | 9-bin, per site: v+g 1.32 → 0.18 ms, HVP 5.1 → 0.84 ms; production legacy port: one HVP 17.1 → 7.4 s (2.3×), CPU of a call-heavy fit ~2.3× lower (MR !46; `261214-member-block-real-fit`) | 241f322 | ready, CI green, no review | none | values bitwise; Jacobian ≤ 8e-13, HVP ≤ 6e-10 relative (αs row), at the reference's own floor. **Not bitwise** ⇒ a stock exact fit's path separates (iteration 18 in the test) but reaches the same minimum (max \|dx\|/σ 1.3e-3) | build |
| `hvp-fo-memo-on46` (ours, **local, unpushed**, no MR) | per-site HVP without the discarded value; fixed-order member Hessian columns reused at the same point | H, P | 45-HVP covariance at one point −24 % on top of !46, 1 thread, 9-bin cache (`scetlib-replay-structure/261215-hvp-cost-next`) | on !46 (also `hvp-fo-memo` on 241f322) | local; production A/B waiting on Luca | none | bitwise on the 9-bin cache | build |
| **scetlib !43** (ours) hvp-memo-per-point | Python HVP memo keeps all directions at the current point (≤ P+2 entries) | P, I, S-start; also the stock minimiser's repeats | mechanism: post-fit pays its dense Hessian 3× (664/672/647 s on 1050 bins); 23 % of a stock fit's HVPs are bitwise repeats after rejected steps (`ad-fit-speed` Findings/MEMO). REALM (GN + memo + !46 port): covariance 243 s = 45 HVPs. MR itself: "not tested on a real fit" | 241f322 | ready, CI green, no review | none | **bitwise** (returns the stored array) | Python only (`py/scetlib_tf.py`, imported from source by `xsec_backend.py`): swap the file, no recompile; no flag |
| **scetlib !47** (ours) second-order-switch | run-time switch that zeroes σ's own second derivatives in the TF payloads, above !43's memo | H (enabler of GN) | see GN row | **on !43** | ready, CI green | none | bitwise when off; exact-after-off == fresh, bitwise | Python only; driven by rabbit flag. **Optional**: #806 installs the same switch by wrapping on builds without it |
| **rabbit #250** (ours) param-model-curvature + **WRemnants #806** (ours) | `--minimizerParamModelCurvature approximate`: param model's own curvature dropped only while minimising; cov/EDM/impacts/sat end point exact | H (≈90 % of a fit), S | LADB full fit 47 min vs 6.2 h (minimisation 475 s vs 20133 s, 44 vs 977 HVPs); sat sub-fit 1549 vs 17033 s (11×). **4 of 12 GN runs land on a second, genuine minimum** (+5.4 NLL, αS −1.05 σ, qT ≥ 20 GeV nuisances); one restart with those reset recovers the reference on both cards (`ad-fit-speed` Findings 4, 6, 7, REALA/REALB) | #250 on rabbit main cc42af6; #806 needs #250 (+ !47 optional) | #250 ready, CI green, no review; #806 ready (body still says "draft until deps land"), CI green, approved by davidwalter2 | none | **approximate path**: same minimum to ~1e-6 when it lands there; may land elsewhere | **runtime** rabbit flag |
| **rabbit #251** (ours) saturated-precond-reuse | saturated sub-fit's first preconditioner built from the post-fit Hessian + n_sat bin-scale HVPs | S | saves one dense Hessian (≈ P HVPs) per projection; q unchanged to 1.7e-13 on a toy; not timed at scale (`ad-fit-speed/261215-rabbit-hessian-reuse`) | **on #244** (`_cached_fit_hess`) | draft, CI green | — | round-off | **runtime** opt-out `--noSaturatedHessianReuse` |
| rabbit #244 (davidwalter2) direct analytical Hessian | BLAS Hessian/Fisher for dense Ones/ABCD likelihoods; caches tf-trust-exact final Hessian | none for us | — | main 1f3cc8c | approved, CI green | — | — | `--noDirectHessian`. **Falls back** for regularizers and for param models other than Ones/ABCD, i.e. our walled SCETlib fits; its Hessian cache is for `tf-trust-exact` (we use trust-constr). Needed only as #251's base |
| rabbit #246/#247/#249 (davidwalter2) | multi-GPU sharded direct Hessian / `--gnWarmStart` / `--hessianPacking` | none for us | — | stacked on #244 | approved, CI green | — | — | all need the direct builder ⇒ not applicable to the SCETlib param model. #247 is a *different* GN (likelihood-level, PSD), not a substitute for #250 |
| rabbit main cc42af6 vs pin fdb007ca | 31 commits, incl. #243 (scatter-free preconditioner transforms, eager global impacts avoiding ~18 s tracing, stat-only impacts block) and #248 | P, I, S (small) | not measured on AD fits | — | merged | — | "preserving numerical results" (#243) | separate rabbit checkout |
| **scetlib !44** (dwalter) sigmaul-rule-build-opt | NNLS/SVD skip inert pdf_eig rows + zero rows; `n_train` from active params (50 → 48 on the test); reuse nominal FO column; skip unused `set_pdf` | **B only** | no timing given in the MR | 241f322 | ready, CI green, no review | no format change, but **a different cache** (rule fit changes) | approximate: off-anchor HVP up to 1.15e-4 relative on the regression cache, values within 1e-8 | build (cache-building tree) |
| scetlib !40 (dwalter) | Clang libquadmath, LHAPDF symbol localisation (mkPDF hangs), gtests | none (build hygiene) | — | 241f322 | ready, CI green | none | zero regression-reference changes | build |
| scetlib !41 (dwalter) | AD rule/cache crash fixes, FO Born-cache serial collision, `prepare_cache` generates `qT_quark_hq` beamfunc grids when HQ is on | none; **may matter for an HQ cache build** | — | 241f322 | ready, CI green | none | zero reference changes | build |
| scetlib !45 (bendavid, draft) | HQ physics: two-loop primary term, unified beam fn, **default selection `mu`** (not `bT_qT`), new nuisances | physics | — | 241f322 | draft, `cannot_be_merged` | **new rule versions 26/27 that collide with softplus v26**; rebuild | changes numbers and defaults | out of the benchmark |
| scetlib !22 (dwalter) autodiff-Ai | angular coefficients, EW, … (origin of !44, κF fix) | physics | — | own line (667 commits) | CI **failed** | rule versions 27/29, **requires rebuilding v25/v26 rules**; conflicts with sigmaul | changes numbers (GeV2topb, GF) | out of the benchmark |
| `origin/hq-matching-improvements` (bendavid, no MR) | inclusive-Z / HQ matching, AD + cache support, contains !45 | physics | — | on !45 | branch | rebuild | changes numbers | out; **conflicts with !46 in `ad_kernel.hpp`** and with `hvp-fo-memo` |

Takeaway: the components that buy fit time are GN (≈ 10× on minimisation, approximate path), !46 (≈ 2.3× per HVP,
near-bitwise), !49 (memory −100 GB and no refits after scale steps, bitwise), !43 (removes the 2nd/3rd dense
Hessian and stock-fit repeats, bitwise) and the local `hvp-fo-memo` (−24 % per HVP after !46). !44 is the only
cache-build component. #244/#246/#247/#249 do nothing for our fits.

### Conflicts (`git merge-tree`, textual only)

| set | result |
|---|---|
| each of !40 !41 !42 !43 !44 !46 !47 !49 onto afaf4b08 | clean |
| every pair among those eight (and `hvp-fo-memo-on46` against each) | clean |
| cumulative afaf4b08 + !40 + !41 + !47 + !49 + !46 + `hvp-fo-memo-on46` + !44 | clean |
| !45 onto afaf4b08 | conflict `ad_data.hpp`, `DrellYanAD.cpp`, `doc/autodiff-design.md` (rule-version 26 collision with softplus) |
| !45 raw × !42/!49, × !44 | regression JSON only (`reference.json`, `cache_reference.json`) |
| !22 onto afaf4b08, and × every other MR | conflicts (`ad_data.hpp`, `DrellYanAD.cpp`, …) |
| `hq-matching-improvements` × !46 / × `hvp-fo-memo-on46` | `ad_kernel.hpp` / + `DrellYanAD.cpp`, `ad_derivs_clad.cpp` |
| Arne's `ad_capacity_65.patch` on afaf4b08 | does not apply (`ad_derivs_clad.cpp:103`); !46 and `hvp-fo-memo` edit the same file |
| rabbit main ⊕ #244 ⊕ #251 ⊕ #250 | clean |
| rabbit #250 × #247 / #249 | `rabbit/parsing.py`, adjacent argparse blocks (trivial) |
| WRemnants #806 onto main cccade8b | `.github/workflows/main.yml` only (CI test list next to #807's) |

Semantic overlaps that a clean merge does not prove: !42 and !46 both edit `node_value` (lines 3227-3286 vs
3344+); !46 commit 2 assumes no member row is live at a conv kind ≥ `n_conv_kinds(fo_lvl, hq_on)` and was **never
tested with heavy quarks on** — the benchmark configuration is exactly that case. !49's key covers !42's
below-grid cells (tested). !47 sits above !43's memo by design (off-calls never touch the memo).

### Proposed stacking order

SCETlib (each line one commit range on top of the previous):
1. afaf4b08 (sigmaul, softplus) — **floor**: + !40 + !41 (no number changes; !41 has an HQ grid fix for builds)
2. + !42 → + !49 (one build; !49 can be turned off at run time, so this build *is* also the "!42 floor")
3. + !46 (both commits, after an HQ bitwise check of commit 2)
4. + `hvp-fo-memo` (if Luca wants an unpushed branch in the benchmark)
5. + !43 → !47 (Python only, any of the builds)
6. !44 only in the cache-building tree.

rabbit: main cc42af6 ⊕ #244 ⊕ #251 ⊕ #250 (one checkout; every toggle is a flag). WRemnants: main cccade8b ⊕ #806
(resolve the CI yaml) ⊕ whatever `261215-repro-gap` needs for Arne's HQ param model and constraints.

Cache: one v26 cache built on step-2's tree (no component changes the format, so every build reads it).

### Minimal benchmark matrix

Builds needed: **X1** = steps 1-2, **X2** = X1 + !46, **X3** = X2 + `hvp-fo-memo` (optional); two copies of
`scetlib_tf.py` (stock, !47-with-!43) on `PYTHONPATH`; one rabbit, one WRemnants.

Runtime toggles: !49 (`SCETLIB_MUF_SHARED`), GN (`--minimizerParamModelCurvature`), #251
(`--noSaturatedHessianReuse`), !43/!47 (choice of `scetlib_tf.py`). Build toggles: !46, `hvp-fo-memo`, !44.

Because !49, !43, `hvp-fo-memo` are bitwise and !46 near-bitwise, a single toggle's cost is best measured **per
call in one process** (one cold and one post-scale-step v+g, one HVP, one 45-HVP dense Hessian, RSS), not by a
full fit whose path (hence time) can change. Full fits are needed only where the path or the phase structure
changes:

| run | build | toggles | what it measures |
|---|---|---|---|
| C0-C4 per-call (one process per build, arms interleaved) | X1, X2, X3 | !49 off/on × stock/memo py | v+g, HVP, dense Hessian, RSS per component |
| F0 full fit (exact) | X1 | !49 off, stock py, `--noSaturatedHessianReuse` | baseline: minimisation / post-fit / impacts / saturated, time + CPU + peak RSS |
| F1 full fit (exact) | X2 or X3 | !49 on, memo py, #251 on | all bitwise/near-bitwise components together; same minimum as F0? |
| F2 full fit (GN) | same as F1 | + `--minimizerParamModelCurvature approximate` | the full stack; minimum check vs F0 (restart recipe if it lands on the second minimum) |
| B0/B1 cache build | sigmaul vs sigmaul + !44 | — | one **lowest-qT** bin group on condor, same shard both arms (never cost from a high-qT subset) |

Scale: Arne's Stage 23 MAIN took 8 h 39 min plus 7 h 17 min for the saturated fit, at ~300 GB per load, so F0
alone is ~16 h; F0-F2 are three gated big loads. Single-toggle full fits (e.g. GN alone on X1) are extra rows to
add only if Luca wants per-component fit-level numbers.

### Decisions for Luca

1. **rabbit baseline**: the production pin fdb007ca cannot take #250/#251 without moving to main (cc42af6, +31
   commits incl. #243's post-fit speed-ups). Benchmark on main, or add an fdb007ca reference run to separate #243?
2. **SCETlib floor**: include !40/!41/!42 in the baseline (needed for !49 anyway; !42 changes numbers only below
   grid / freeze-out — to be confirmed for the HQ card)?
3. **!46 commit 2 with heavy quarks**: run !46's bitwise check on an HQ (`bT_qT`) bin first, or benchmark commit 1
   only?
4. **Unpushed `hvp-fo-memo`** (−24 % per HVP after !46): in the benchmark (build X3) or only after it becomes an MR?
5. **Per-call microbenchmarks + 3 full fits** (above) vs a full-fit matrix per toggle (≈ 16 h and ~300 GB each).
6. **!45 / !22 / `hq-matching-improvements` out** of the benchmark; note that !45 and !22 must renumber their rule
   versions after softplus took v26, and bendavid's branch will conflict with !46 in `ad_kernel.hpp`.
7. **kMaxParams 65** (Stage 23/24 windows + scales): Arne's patch does not apply on afaf4b08; whoever regenerates
   it must check it against !46/`hvp-fo-memo` in `ad_derivs_clad.cpp`.

### Read

Every component we wrote is orthogonal at the code level and format-neutral, so one cache and two or three
compiled trees cover the whole benchmark; the stack is limited by review, not by conflicts (no scetlib MR has a
review yet). The physics risk sits in three places only: GN's second minimum (an optimiser-path effect, already
characterised on the massless LADA/LADB cards, untested on the HQ+lattice setup), !46 commit 2 on heavy-quark
configurations, and !42/!44 changing derivatives or cache content at the 1e-4 level or below. All the speed
numbers are from massless legacy-cache ports; the HQ cache has more AD parameters (12 HQ coordinates, near the
64-parameter limit), so per-HVP costs and the GN gain must be re-measured, not extrapolated.

---

## Findings

1. No open performance change (!42 !43 !44 !46 !47 !49, `hvp-fo-memo`) touches the rule format; v26 caches built
   on afaf4b08 are readable by every benchmark build — (evidence: `git diff` of `kRuleVersion`/`GlobalData*`, Log).
2. !45 and !22 both claim rule version numbers (26/27, 27/29) that collide with softplus's v26 now on sigmaul —
   (evidence: `git diff mr/45`, `mr/22` in `py/qT/DrellYanAD.cpp`).
3. rabbit #244/#246/#247/#249 do not apply to the SCETlib param model with regularizers (direct builder falls back);
   #247's `--gnWarmStart` is a different Gauss-Newton from #250 — (evidence: PR bodies).
4. #250/#251 need rabbit ≥ 1f3cc8c/cc42af6, i.e. the benchmark cannot stay on the fdb007ca production pin —
   (evidence: merge bases, Log).
5. Arne's kMaxParams-65 patch does not apply to afaf4b08 — (evidence: `git apply --cached --check`, Log).

---

## Open questions

- Is !46 commit 2 (active conv kinds only) bitwise with heavy quarks on? (MR "To check"; the benchmark config.)
- Does `HeavyQuarkSCETlibADParamModel` (Arne, not on WRemnants main) inherit #806's `approximate_curvature`?
  (for `261215-repro-gap`.)
- !44's cache-build speed-up has no measured number anywhere.
