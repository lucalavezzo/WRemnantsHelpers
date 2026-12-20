---
title: Benchmarking the SCETlib-AD speed/memory stack on Arne's bT_qT setup
slug: ad-stack-benchmark
status: active        # active | paused | done | abandoned
created: 2026-12-15
updated: 2026-12-20
---

# Benchmarking the SCETlib-AD speed/memory stack on Arne's bT_qT setup — logbook

**Goal:** Reproduce Arne Reimers's current massive `bT_qT` collider+ASWZ fit (his Stage 23 lineage: Stage 22
plus HQ window nuisances, Stage 24 adds the HQ matching scales) end-to-end on SCETlib `autodiff-sigmaul` +
WRemnants `main` (cache → histmaker → prediction → card → fit). Then measure what each component we developed
buys, alone and stacked: Gauss-Newton minimisation, the muF rule-replay changes, the PDF-member derivative
changes, the HVP memo, and the other open SCETlib MRs. Measure wall time, CPU and peak memory per fit phase
(minimisation, post-fit Hessian/covariance, saturated sub-fit, impacts), plus the cache build. Done when there
is a table of components × phases with time/CPU/memory, a check that each variant reaches the same minimum,
and a recommendation of which components to merge.

---

## START HERE (status as of 2026-12-20)

- **State (12-20, closing):** all benchmark work DONE; SUMMARY.pdf written; knowledge updated; `fitterAD.sh`
  two-leg recipe committed and validated; everything pushed to WRemnantsHelpers. Handed off: WRemnants #808 →
  alphas-a2 (offered after alphas-34 declined; pending); the SCETlib kMaxParams 65 MR → alphas-a2.
- **Next action:** none in this study. Open items for whoever picks it up: robustness of the recipe from several cold
  starts; the extra post-fit Hessian under the preconditioner; HQ AD θ = factor √2 (ask Arne); L2(0) ≈ 0 physics;
  the eigen-spectrum check of the valley; the local C² wall code (no PR, no evidence it helps).
- **Blocking on:** nothing.
- **Running:** nothing.
- **Summary:** [SUMMARY.pdf](SUMMARY.pdf), covers through 2026-12-20 (first version)

---

## HARD RULE — timing (Luca 2026-12-15; applies to every benchmark job in this study, no exceptions)

1. Every timed job (per-call timings, fits, the comparison legs) is pinned to its own **disjoint set of 128 physical
   cores** (`taskset`/`numactl` on physical-core IDs, never hyperthread siblings of another job's cores), with
   `threads=128`. Record the core list, `nproc` seen by the job and the node's load average at start and end.
2. Report **CPU-seconds next to wall time** for every phase (minimisation, post-fit Hessian/covariance, saturated
   sub-fit, impacts; per call for the micro-benchmarks), plus peak RSS. A number without both is not a result.
3. When jobs run concurrently, **one variant is also run alone** (nothing else of ours on the node) as an interference
   check, and the alone/concurrent ratio is reported next to the comparison. If interference exceeds noise, the
   comparison is redone sequentially.
4. Variants that are compared against each other run under the same conditions (same core count, same concurrency
   pattern); otherwise they are not compared.

## Ledger (every open item; update on each dispatch/return)

| # | item | kind | owner | depends on | status |
|---|---|---|---|---|---|
| L1 | WRemnants PR: HQ name bridge (`hq_*` identity names, zero centrals, HQ impact groups), ported from Arne's `stage14_from_upstream_wremnants.patch` | code PR | worker `261215-hq-name-bridge` / orchestrator | — | PR [#808](https://github.com/WMass/WRemnants/pull/808) (12f56654): full CI green 12-16, READY for review 12-16 18:40; hodor P2 (HQ groups in styles grouping) fixed a60ae3ab; 4 open points in the PR body |
| L2 | `kMaxParams` 64 → 65 as a LOCAL patch in the cache tree (adapted from Arne's `ad_capacity_65.patch`); no MR, no cost measurement (Luca) | local patch | worker `261215-cache-build` | — | folded into L3 12-15 (task `261215-kmaxparams` cancelled) |
| L3 ✅ | Runcard (Stage 23/24 physics, windows + scales registered, softplus s=0.02, QED off) + cache-build tree (sigmaul + !40 + !41 + !42 + !44 + L2) + condor plan; pilot after L2 | cache | worker `261215-cache-build` | L2 for the build | DONE 12-15: runcard + tree `scetlib-s24-cache` (25579f9e) + smoke (65 params, 2.8 core-h/bin, 4.8 GB) |
| L4 | Full 770-bin cache build (condor + lowest-qT bins locally), merge, qualify | cache | orchestrator | L2, L3 | ✅ QUALIFIED 12-17 (`261217-cache-qualify`); MERGED 12-17 00:39 (`merged/hq_btqt_s24_261215.npz`, 536 MB); qualification next. Was: RUNNING (mostly LOCAL since 21:3x, see the Log incident): 11 original qT [0,0.5] bins (PIDs 546677-546687) + dispatcher v2 on `missing_v2.txt` (217 jobs, 24×8 threads) + condor job0001; 2 shards done; then merge `--check 3` + qualify vs live SCETlib |
| L5 ✅ | Histmaker → massive theory correction → setupRabbit card | chain | orchestrator / `261217-chain-run` | L1, L4 | DONE 12-17 17:07: card `/ceph/.../261217_Z_2D_card_hqs24/ZMassDilepton_ptll_yll_adexclpdf/ZMassDilepton.hdf5`; model test passes |
| L6 ✅ | Benchmark builds on the baseline tree: +muF (!49), +PDF (!46), +HVP reuse (!43; other session's #2/#3 MR on !46), +GN (!47 on !43, rabbit #244/#251/#250, WRemnants #806) | builds | worker `261216-bench-builds` | — | DONE 12-16: `bench-scetlib-{F,M,P,H,MPH}` (+ `pyovl/py43`, `py4347`), `bench-rabbit-{main,gn}`, `bench-wrem{,-gn}`; bitwise checks pass; variant selection in the task Result |
| L7 | Per-call timings (value+grad, HVP, dense Hessian, memory): each group alone and stacked | measurement | worker `261217-percall-timings` | L4, L6; timing HARD RULE | ✅ DONE 12-18 (sequential, `table_seq.md`) |
| L8 | Full fits, every phase timed: exact E0 = F, E1 = MPH + py43; GN ladder G1 = F + py4347, G2 = M + py4347, G3 = MPH + py4347; `threads=128` in the model spec; each checked against E0's minimum | fits | `261218-timed-fits` ✅ DONE 12-19 (E0/E1 converged, same minimum; G1-G3 not converged + post-fit crash) | L5, L6; timing HARD RULE | not started |
| L8c | GN convergence fixes (A/B/C), exploratory, then re-time the winner for G1-G3 | fits | worker `261219-gn-convergence` | L8 | ✅ DONE 12-19: only GN→exact (A) converges (−17 % CPU vs E1); B/C fail |
| L8d | Test D: all-C² walls (union row scaled, #807 refusal lifted, LOCAL branch) + trust-krylov, exact and GN on MPH | code + fits | worker `261219-c2-walls` | — | ✅ DONE 12-19: cold walled krylov FAILS (+220 / +254); code local |
| L8e | "Before" fit for the walled setup: F (baseline build), exact, all-C² walls + trust-krylov, cold; with D-exact/D-GN gives the before→after headline for the recommended minimiser. No ladder for unconstrained krylov (reference only) | fits | — | L8d — D did NOT confirm; on hold | on hold |
| L8f | A′: GN cold → warm exact trust-constr with full spectral preconditioning (+ A″: GN capped at 200 it → same) | fits | worker `261219-gn-precond` | L8c | ✅ DONE 12-19: A″ (GN 200 → precond exact) converges, 0.358M CPU-s vs E1 1.757M (−80 %); re-time under HARD RULE pending |
| L8g ✅ | HARD-RULE re-time of the recipe on MPH: GN cap 100/150/200 → precond exact, + X40 (exact cold ~40 it → precond exact, no GN) to separate GN from the preconditioner | fits | worker `261219-recipe-retime` | L8f | DONE 12-19: R150 best, 2724 s / 0.340M (5.2× vs E1, ~18× vs E0) |
| L8b | Projected ptll saturated sub-fit (fitterAD saturated step, preconditioned, warm): S0 = F from E0, S1 = MPH+!43 from E1; HARD RULE, after L8g | fits | worker `261219-saturated-subfit` | L8, L8g | ✅ DONE 12-20: 5.0× (0.853M vs 4.29M CPU-s), same result |
| L10 | `fitterAD.sh` two-leg recipe (default exact → precond exact; `--gauss-newton` GN 200 → precond exact; `--single-leg`), validated on MPH | code | worker `261220-fitterad-two-leg` | L8g | ✅ DONE 12-20 (6af19bc): default 2.5×, `--gauss-newton` 3.9× vs E1, same result |
| L11 | SUMMARY.tex + knowledge write-up | write-up | study-summarizer / knowledge-curator | all | ✅ DONE 12-20 (SUMMARY.pdf; knowledge notes) |
| L9 ✅ | MR for the other session's HVP changes #2/#3 | code MR | Luca's other session | — | opened: scetlib-cms !50 (`hvp-fo-memo`, draft, fa8e5d41) directly on afaf4b08, NOT on !46; merges cleanly with sigmaul, !46 and the baseline tree |

---

## Log

### 2026-12-20 (late) — fitterAD two-leg recipe DONE; handoffs; push
- [261220-fitterad-two-leg](261220-fitterad-two-leg/LOGBOOK.md) DONE: `workflows/fitterAD.sh` (6af19bc) runs the
  constrained main fit in two legs by default (exact cold `--leg1-maxiter` 40 → warm exact + full spectral
  precond → post-fit); `--gauss-newton` = GN 200 → the same; `--single-leg` = old behaviour (dry-run identical in 7
  flag combinations). Validated on the real card, alone on 0-127:
  - default: 1.62 h / 0.720M CPU-s (2.5× vs E1);
  - `--gauss-newton`: 1.07 h / 0.469M CPU-s (3.9× vs E1).
  Both reach E1's minimum (≤ 7e-6σ) and reproduce its post-fit (σ ≤ 2.7e-5, impacts ≤ 5e-6; saturated 734.28 / 84.99 %).
  Open: one extra dense Hessian in the post-fit with the preconditioner (~400 s; probably a !43 memo miss); the
  "leg 1 converged" branch is untested in a real fit; `--gauss-newton` needs the GN rabbit (#244/#251/#250).
- Handoffs (Luca: close here): WRemnants #808 → session alphas-34; the new SCETlib MR kMaxParams 64 → 65 → session
  alphas-a2 (messages sent with full context). alphas-a2 ACCEPTED (owner of !50): branch `ad-capacity-65` on plain
  afaf4b08, building in v69; it pushes + opens the draft MR on Luca's direct go. #808: alphas-34 DECLINED (kept on the JAX-port work by Luca); re-offered to alphas-a2 (same HQ setup), acceptance pending; if refused, back to Luca.
- MR_EVIDENCE.md corrected (E0 13.87 h / 112 it; E1 67 GB; !47 section = final GN result); the five peer sessions
  told.
- Pushed to WRemnantsHelpers: the study (text files only; npz/hdf5 on ceph, images not tracked), fitterAD.sh, and
  the knowledge notes this study edited.

### 2026-12-20 — projected ptll saturated sub-fit (L8b) DONE
- [261219-saturated-subfit](261219-saturated-subfit/LOGBOOK.md): fitterAD's saturated step (preconditioned, warm),
  each run alone on cores 0-127.
  - S0 (F, warm from E0): 4.29M CPU-s, 9.35 h, 198 GB. S1 (MPH + !43, warm from E1): 0.853M CPU-s, 1.88 h, 66 GB:
    **5.0× less CPU, 5.0× less wall.**
  - Sub-fit alone: S0 3.59M CPU-s, 66 it, 823 HVPs; S1 0.747M, 80 it, 769 of 899 HVPs run (!43 served 14 %); per HVP
    4.4k vs 1.0k CPU-s.
  - Dense Hessians: F 3 (676k CPU-s, 88 min); the stack 2 × ~7 min, its preconditioner reference from the !43 memo in
    10 s.
  - Same result: 2ΔNLL 72.103 / 39 ndf, p 0.099 % in both (agree to 5e-8); end points within 1.1e-3σ.
  - Full fitterAD fit incl. the saturated test: 2.66M CPU-s (stack, exact E1-type main fit) vs 11.35M (F): 4.3×.
  - Open (not chased): per-call × counts under-predicts the sub-fit by 10-29 % (rabbit overhead of the 3771-param
    model?). The ptll projection fails (p 0.1 %) while the full saturated test passes (p 85 %): the known CT18Z
    pattern, not caused by the build.
- **Study complete** for the benchmark questions; next: SUMMARY.tex (study-summarizer), then the knowledge write-up,
  and the held decisions (cap 150/200, the fitterAD recipe change).

### 2026-12-19 (late) — recipe re-timed under the HARD RULE
- [261219-recipe-retime](261219-recipe-retime/LOGBOOK.md) DONE: each run alone on cores 0-127; HT siblings 0-1.7 %
  busy, MemFree ≥ 414 GB. All four reach E1's minimum (|Δloss| ≤ 1e-10, |Δx| ≤ 7.6e-6σ, Δα_s ≤ 7e-7σ); exit 0.
  Minimisation only (each process also pays ~70 s of setup):
  | run | GN leg | precond exact leg | total |
  |---|---|---|---|
  | R100 | 611 s / 74k, 100 it | 2839 s / 356k, 49 it | 3450 s / 0.431M |
  | **R150** | 854 s / 104k, 150 it | 1870 s / 235k, 28 it | **2724 s / 0.340M** |
  | R200 | 1104 s / 135k, 200 it | 1822 s / 230k, 28 it | 2926 s / 0.366M (= A″ to 2 %) |
  | X40 (no GN) | exact cold 2437 s / 309k, 40 it | 2495 s / 315k, 51 it | 4932 s / 0.624M |
  | E1 / E0 | | | 13875 s / 1.757M; 49932 s / 6.355M |
  - **R150: 5.1× less wall, 5.2× less CPU than E1; ~18× less than E0.** The preconditioner alone (X40) gives 2.8×,
    Gauss-Newton the remaining 1.8×: its iterations are cheap and it hands over where the whitening is well
    conditioned. Flat between caps 150 and 200; worse below ~150 (R100 hands over at +0.37 before reaching the valley,
    so the whitening misses the soft direction).
  - GN is deterministic (R100/150/200 = G200 to 16 digits). RSS 62-65 GB.

### 2026-12-19 (evening) — A′/A″: GN + preconditioned exact leg WORKS
- [261219-gn-precond](261219-gn-precond/LOGBOOK.md) DONE. Exits checked in time_v.txt.
  - The spectral preconditioner whitens with |H| = Q|Λ|Qᵀ (absolute values; floors only below the rank cutoff), so
    the indefinite Hessian at G3's end is fine (2 negative eigenvalues, κ 1.26e6).
  - **A′ (G3 endpoint → exact trust-constr + full-scope spectral precond):** gtol after 34 it (A: 84), 199 HVPs
    (A: 1016), 0.208M CPU-s incl. the 51k reference Hessian (A: 1.122M; 5.4× less). E1's minimum: Δloss −5e-11,
    max |Δx| 7.4e-6σ, α_s 1.7e-7σ.
  - **A″ (GN capped at 200 it → the same preconditioned leg):** GN leg 0.131M (ends +0.099), precond leg 28 it /
    0.227M, converged to E1's point (Δloss −1.5e-10, 7.0e-6σ). **Total 0.358M CPU-s vs E1 1.757M (−80 %)**;
    G3 → A′ = 0.552M (−69 %).
  - Caveat: NOT under the HARD RULE (two NUMA nodes, overlapping runs, load 130-250); compare CPU-s and iterations.
  - Open: re-time G200 → A″ alone on 0-127; try caps of 100-150; `fitterAD.sh --gauss-newton`'s second call must
    become a warm preconditioned minimisation (now `--noFit`); knowledge candidate (task Finding 5).

### 2026-12-19 (afternoon) — test D (C² walls + trust-krylov): NO
- [261219-c2-walls](261219-c2-walls/LOGBOOK.md) DONE.
  - C² code works, LOCAL only: worktrees `bench-wrem-gn-c2` 4c4c7ba5 / `bench-wrem-c2` 480b7c75; union scale 2.52e4,
    d = 4e-8; refusal removed; corner-C² test passes; diff `261219-c2-walls/c2_union_scale.diff`.
  - **Cold walled trust-krylov fails badly.** D-exact crawls along the union row's λ4 face on the δλ2 < 0 side:
    +220 at 171 it, α_s −9.2σ, stopped. D-GN stalls at +254 (wall inactive, like the unwalled CG, hq_mum_b 37σ).
  - Why: ramp width d = 4e-8 ≪ the trust-region steps, so a face still looks like a 1.8e7 curvature jump (the §21
    pattern). The unwalled CE crosses the λ4 < 0, δλ2 < 0 quadrant on its way down; the wall blocks that crossing.
  - Contradicts constraint-options §6. Cold trust-krylov is the slow part on this setup, not the constraint
    handling. Untested: walled trust-krylov as a WARM leg from inside the region; a wider ramp (wall convention:
    Luca's call).
- Luca asked whether rabbit's preconditioner addresses the valley: yes for warm legs (#194: 3.1× fewer HVPs on warm
  sub-fits), slower for cold fits. None of the benchmark fits used it. Proposed A′ = GN cold, then a warm exact leg with
  full spectral preconditioning (check how negative eigenvalues are handled: the exact Hessian is indefinite at G3's
  end).

### 2026-12-19 (afternoon) — GN convergence tests
- [261219-gn-convergence](261219-gn-convergence/LOGBOOK.md) DONE. Minimisation only; timings cross-NUMA/loaded, so
  read CPU-s and iterations. Exits checked in time_v.txt.
  - **A (exact trust-constr, warm from G3's endpoint): converges to E1's minimum** (Δloss −2e-10, max |Δx| 6.5e-6σ;
    84 it, 1.12M CPU-s). G3 + A = 1.465M CPU-s vs E1 1.756M: −17 %.
  - **B1/B2 (GN, barrier 1e-3 / 1e-4): not converged** (600 it, +0.022 / +0.019, λ2 off ~0.4σ). They follow nearly
    the same path, so the barrier is NOT what holds GN: the trust radius collapses to ~1e-2. GN's curvature is wrong in
    the curved TMD λ2/δλ2/λ4 valley (the exact Hessian at G3's end is indefinite).
  - **CE / CG (trust-krylov, unconstrained): both miss.** CE stalls at +2.14 with physical λ2 = −1.27 (stopped at
    213 it); CG runs far off (+262, hq_mum_b 38σ; stopped at 557 it). Unconstrained is not even a usable reference.
  - E1 spends ~65 % of its CPU crawling the same valley. **This weakens the constraint-options hypothesis that the
    plateau is trust-constr's barrier handling: the valley (corr(λ2, δλ2) = −0.997) looks like the main cost.** Test D
    will tell whether walls change it.
  - Recommendation: GN as a first leg (cap ~150-200 it, untested), then a warm exact leg on the full vector; don't tune
    the barrier. `fitterAD.sh --gauss-newton`'s second call uses `--noFit` and would crash at a non-minimum: needs a
    code change.

### 2026-12-19 12:00
- [261218-timed-fits](261218-timed-fits/LOGBOOK.md) DONE (L8). Tables: `timing_table.md`, `compare_vs_E0.txt`.
  - **E0 (F, exact):** 15.41 h wall, 7.06M CPU-s, 197 GB; minimisation 13.87 h, 112 it (not 107: correction), 1902
    HVPs; post-fit ~90 min (3 dense Hessians).
  - **E1 (MPH + !43):** 3.98 h, 1.81M CPU-s (0.26×), 67 GB; minimisation 3.85 h, 151 it, 1976 of 2701 HVPs run
    (memo 27 %); post-fit 6.5 min.
  - E1 = E0: Δloss 4e-11, max |dx|/σ 8e-7, Δα_s 2.4e-7σ, covariance within 2e-6, impacts within 3e-7; no active face.
  - Per-call × call counts predict the minimisation CPU-s to within 5 %.
  - **G1-G3:** not converged AND crashed in the post-fit (`face_held_covariance: ... not positive definite ... not
    a minimum`), so no covariance or impacts. G1 = G2 bitwise: +0.0582, max 1.24σ in λ2/δλ2, Δα_s −0.014σ.
    G3: +0.0532, 1.09σ, Δα_s −0.012σ. Not the ad-fit-speed second minimum.
  - Correction: my earlier "post-fit covariance 1433 s" for G1 was the attempt that then crashed.
  - **Queue bug:** `rc=0` came from `perf stat -I`, which always exits 0; the real code is `Exit status` in
    `time_v.txt`. Both other workers were warned (B1 likely affected).

### 2026-12-19 11:00
- [261219-constraint-options](261219-constraint-options/LOGBOOK.md) DONE (design note, no fits). Recommendation:
  C² soft wall + trust-krylov, run as GN + a short exact tail, with an endpoint KKT/active-face check and a constrained
  polish only if a face is active. No reparametrisation; trust-constr tuning only shortens the early barrier stages.
  - The union corner does NOT block a C² wall: with the C² ramp, P(-g) is cubic, i.e. degree-3 homogeneous near the
    corner, hence C². The #807 refusal is only because the union Condition has no `scale=` (so it would use relu²).
    Fix: ~10 lines in WRemnants (a scale for the union row, ~2.5e4; lift the refusal) + a corner C² test.
  - Slacks at E1's minimum in post-fit σ: λ2_ν 5.75; TMD cubic 0.17 (effectively λ4 ≥ 0, L2(0) = 5e-8); union corner
    0.65σ. The cubic face is only Δloss 0.014 away.
  - CORRECTION to my barrier story: the plateau is not the barrier's own bias (E1 sits 2 h at μ=8e-4, bias ~1e-5,
    with 0.02 still to go). It is slow sub-problem convergence near a weakly interior row, likely trust-constr's slack
    scaling throttling λ4 steps (hypothesis). GN's gap is likewise an unconverged sub-problem (indefinite exact
    Hessian at G3's end), not bias.
  - Predictions for `261219-gn-convergence`: CE reaches the minimum with no plateau; CG converges (barrier = GN's
    problem) or stalls (GN needs the exact tail = test A); B1/B2 help only early.
  - Decisions: Luca (+ Arne) lift the #807 refusal / union-row scale; Luca: is "walled trust-krylov + KKT check"
    acceptable as the nominal minimum.

### 2026-12-19 10:30
- Knowledge-curator pass DONE: 6 lessons promoted (`scetlib_ad_cache_build_parallelism.md`, `scetlib_ad_cache_condor_build.md`,
  `runtime_bootstrap.md`, `nominal_workflow.md`, new `scetlib_ad_heavy_quarks.md` (OPEN), `rabbit_minimizer_tolerances.md`;
  AGENTS.md knowledge list; memory index trimmed under its limit). Candidates not yet promoted: HQ beamfunc grids written
  into the reference tree; condor default image `latest` ≠ v69; param-model `threads=0` means 768; symlinked
  `wremnants-data` breaks wums meta-info.
- The `rabbit-jax-test` session (Luca: speed-test JasonMoho/scetlib-verus-jax vs C++/clad) asked for our cache, build,
  harness and reference numbers; replied with paths, commands, reference numbers and which cores/memory to avoid.

### 2026-12-19 10:00
- [261219-loss-trajectories](261219-loss-trajectories/LOGBOOK.md): loss vs wall/iteration plots. The barrier plateau
  (~0.02 above the minimum) costs ~2 h of E1 and ~7.5 h of E0; GN never leaves it (0.05-0.06).
- Convergence criterion discussed with Luca: Δloss ≲ 1e-4 above the minimum (worst-direction offset ≤ 0.014σ). Both
  plateaus are far from converged (0.02 → up to 0.2σ).
- Evidence note for the MRs: [MR_EVIDENCE.md](MR_EVIDENCE.md), sent to the five peer sessions (alphas-34, -a2, -74,
  -c1, -2b) so whichever owns !43/!46/!47/!49/!50/#808 posts its section (Luca).
- Dispatched `261219-constraint-options` (design note: smooth walls / reparametrisation / trust-constr tuning /
  hybrid) and a knowledge-curator pass with 6 lessons (thread caps, low-qT threads, XRootD-first segfault, histmaker
  double pass, HQ AD θ = factor √2, barrier plateau).
- `261219-gn-convergence`: test A's first try failed (warm-start key 'results_asimov' missing; requeued); B1 and CE
  running, A/B2/CG queued; ETA all ~14:00.

### 2026-12-19 — L8 first look; Gauss-Newton does not converge with hard constraints
- From the fit logs (orchestrator):
  - G1 3 h 03 min / G2 3 h 43 min / G3 56 min: all hit maxiter 600 (status 0, optimality 0.044-0.056).
  - E1 3 h 59 min, converged by gtol in 151 it (minimise 13,875 s, covariance 372 s, impacts seconds).
  - E0 still in its post-fit after 12.9 h of minimisation (107 it).
  - Exact minimum 367.13772 (E0 = E1). GN endpoints 367.1959 (G1 = G2, identical paths) and 367.1909 (G3): +0.05-0.06.
  - Cause: trust-constr's barrier parameter stuck at 0.004 for GN (two sub-problem convergences, then none); the exact
    fits reach 1.3e-6. No face is active at the minimum (slacks 0.093 / 0.0135 / 7.4); the GN endpoint holds the TMD
    large-b cubic at 0.049 instead of 0.0135. The earlier fast GN (ad-fit-speed: 46 it, 324 s) used the soft wall,
    not hard constraints.
- Luca: run fixes as exploratory concurrent tests, then re-time the winner under the HARD RULE. Dispatched
  `261219-gn-convergence`: A = GN then exact (warm from G3's endpoint), B = GN with `--minimizerInitialBarrier`
  1e-3 / 1e-4, C = unconstrained trust-krylov, GN and exact (an "ideal" reference, not equivalent). The L8 worker was
  resumed for the per-phase table + minimum comparison once E0 ends.

### 2026-12-18 (morning)
- [261217-percall-timings](261217-percall-timings/LOGBOOK.md) DONE: per-call costs on the real setup.
  - Runs were all SEQUENTIAL on cores 0-127, THP off, membind node 0. The concurrent pairs were abandoned: NUMA node 1
    had ~1 GB free and ran F 25-47 % slower, so per HARD RULE 3 everything was redone sequentially. F was repeated
    3×; CPU-s drifted up to 16 % overnight at constant instruction counts, so ratios are ±10 %. Table:
    `261217-percall-timings/table_seq.md`.
  - CPU-s / F: **P (!46) 0.23-0.27 on every call** (LG, HVP, dense Hessian). M (!49): time ~0.9-0.94 but **RSS
    192 → 56 GB**. H (!50) alone: ~0.96-1.03, 4.6 % fewer instructions. On top of !46 it shows: MPH vs P, HVP
    806 vs 876 CPU-s (-8 %), dense Hessian 45.4k vs 49.0k (-7 %). MPH (= E1 per call): 0.24-0.26 at 0.3× memory.
  - !43: scripted sequence, F executes 198/201 HVPs vs 80/201 with !43; post-fit Hessians 2 and 3 take 1.2 s
    instead of ~1450 s.
  - GN switch: an HVP is ms instead of 25 s, with no SCETlib call.
  - Absolute F numbers: LG ~1600 CPU-s (12.5 s wall), HVP ~3200 (25 s), dense Hessian 182k CPU-s (24 min), 192 GB.
  - Agreement: every variant is bitwise to F except !46 variants at round-off (≤ 1.7e-13).
  - For L8: use the 0-127 slot (THP off, membind 0); run under `perf stat`. With GN on, the curvature is indefinite
    away from the minimum (param-model block eigenvalues -3757 to 163); only the fits will show whether it matters.

### 2026-12-17 17:10
- L5 DONE.
  - Histmaker exit 0: 2 h 14 min, 178 GB, 46,936 files, 4.7e9 events. It reads the files twice, which explains the
    counter restarts.
  - Card: `/ceph/.../261217_Z_2D_card_hqs24/ZMassDilepton_ptll_yll_adexclpdf/ZMassDilepton.hdf5`.
  - Model test exit 0 (3 min 53 s, 197 GB): fitting 57 of 65 + 2 envelope; priors on 53 incl. HQ; NPDomainConstraints
    softplus; LatticeCSTerm armed (warning: its lattice-only internal refit did not converge); finite prefit.
  - Prefit saturated 2ΔNLL = 219,792 / 775 ndf (test card: 864). Luca: expected, because α_s is blinded and a blinded
    `--noFit` prefit sits at anchor + offset. A start check would need `--unblind`.

### 2026-12-17 15:20
- **Correction:** the clean rerun ALSO prints "RDataFrame::Run: event loop was interrupted" right after "begin event
  loop". The message is benign in this histmaker (it shows up in a normal run), so the 14:50 restart was probably
  unnecessary: a wrong inference on my part. Cost ~30 min. The rerun runs at 1.74e6 evt/s (11.5k of 46.9k files in
  10 min) → done ~16:00.

### 2026-12-17 14:50
- Luca: /scratch was restarted. The running histmaker's log then showed 3× "RDataFrame::Run: event loop was
  interrupted" and a progress counter restarting at file 0, at ~1.3e6 evt/s (~20× the earlier rate). An interrupted
  loop is not trusted, so I killed it (13.9 h in) and relaunched cleanly; old log kept as
  `261217-chain-run/logs/histmaker_hqs24.attempt1_interrupted.log`. At the new rate the full run takes ~70-100 min.
  `scripts/after_histmaker.sh` then runs the card and the model test automatically (log `logs/after_histmaker.log`).

### 2026-12-17 09:00-09:30 — why the histmaker is slow (Luca: "scratch is usually much faster")
- Data path: `/scratch/submit/cms/wmass/NanoAOD/` = NFS4 from `submit30:/export/scratch` (nconnect=16), ~7 TB.
  4.26 TB read in 8 h (~150 MB/s average; 25-360 MB/s in samples).
- Measured on submit82:
  - one `dd iflag=direct` of a 222 MB file: 111 MB/s; 8 files in parallel: 122 MB/s total, so the aggregate does
    not scale with streams.
  - NIC bond0 100 Gb/s, nearly idle (rx 17 MB/s).
  - NFS READ (mountstats over 15 s): ~0.9 ms server RTT per op, but ~4.5 s queue time per op before transmission.
    Requests wait on the client side for RPC slots, i.e. the server grants few slots/credits: submit30 (or its
    nfsd) looks saturated, likely by other clients. Metadata ops are fast (ls 47 ms, stat 4 ms).
  - Separate: submit82 is swapping (swap 133/139 GB, ~145 MB/s swap-in). The swapped memory belongs mostly to another
    user's 5 `xrdcp` processes (15-36 GB swapped each), not to the histmaker (<1 GB swapped).
- Not on our side; no other copy of the NanoAOD on ceph (`/ceph/.../store/wmass` has only NanoGEN/lowPU).
  Options: wait (~5 h at the morning rate), or ask the submit admins about submit30.

### 2026-12-17 (morning, 2)
- [261217-cache-qualify](261217-cache-qualify/LOGBOOK.md) DONE: the **cache is usable**.
  - Against live SCETlib (same tree/card): values ≤1.8e-14 at the anchor and ≤8.8e-8 displaced; Jacobian ≤1.7e-6 and
    HVP ≤3.4e-6 dlnσ. Fresh live runs with nodes re-placed: ≤2.6e-4 (αs=0.120, forward lowest-qT bin).
  - Internal FD over all 770 bins: slopes ≤2e-10, HVP ≤6e-8.
  - Structure correct: 770 bins on Arne's grid, 65 names in registry order, rules v26; the fingerprint refuses a
    changed softplus_s.
  - Anchor central matches Arne's Stage 22 central CSV on all 770 bins to ≤1.8e-14.
  - !44: no bin hit the NNLS cap. !42: its region is unreachable with this card (code reading: λ=0, muF ≥ 1.40 GeV
    sits above the grid knots).
  - Load cost: 190-199 GB RSS; first evaluation 182 s, then ~15 s per point at 32 threads.
  - **Side finding (SCETlib, physics):** a runcard HQ factor f equals AD θ = 2·log2 f, not log2 f (card FD slopes are
    exactly 2× the AD slopes for hq_mum_b/c and hq_blend; card ×0.5 on charm matching gives NaN, as AD hq_mum_c=−2 does).
    So a unit prior on hq_blend/hq_mum means a factor √2 window/scale variation, not 2. It doesn't touch the
    benchmark. → Luca / Arne / SCETlib.
- L4 ✅.

### 2026-12-17 (morning)
- [261217-chain-run](261217-chain-run/LOGBOOK.md) paused, the histmaker is running.
  - Step 1, the massive correction: done, 13.6 min wall at 128 threads, 96.8k CPU-s, 189 GiB, all finite;
    cache/MiNNLO central ratio 0.718-1.072. Path:
    `/ceph/.../261217_theorycorr_hqs24/..._adcorrHQS24_CorrZ.pkl.lz4`.
  - Step 2, the full histmaker (PID 1032854, -j 300, ~175 GB): 20.9k of 46.9k files after 3 h 50 min, I/O-bound on the
    shared /scratch mount (443 ms per read, ~294 threads in D state); 10-18 h more.
  - Steps 3/3b, card and model test: scripts ready, resume commands in the task Result.

### 2026-12-17 00:45
- Dispatched in parallel: `261217-cache-qualify` (replay vs live SCETlib, structure, the !42/!44 open questions) and
  `261217-chain-run` (correction → full histmaker → card + a model load check, no fit). The chain worker stops if the
  qualification fails.

### 2026-12-17 00:40
- **Cache built and merged.** job0210 finished 00:34 (231/231). `merge --check 3` exited 0 at 00:39: 3 shards
  rebuilt bitwise equal, which is also evidence that this tree builds reproducibly.
  `/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches/hq_btqt_s24_261215/merged/hq_btqt_s24_261215.npz`
  (536.2 MB; Arne's Stage 23 cache 536.15 MB) + `.conf`. Log: `261215-cache-build/logs/merge.log`. Wall time from
  submit (12-15 ~18:00) to merge ~31 h, against ~8-10 h had the lowest-qT bins started at 96-128 threads.
- #808: CI green on a60ae3ab (26/26); hodor "Patch is correct"; cmsmwbot ✅ merge. Ready to merge.

### 2026-12-16 20:40
- job0210: muF slot 2 at 85 %, ETA 21:08; slot 3 takes ~3 h at load ~510, so the cache is expected ~00:10 12-17.
  Next check-in 00:11 (trig_01924RksFDbZf4s8C4LQq5Zm).
- #808: hodor flagged a P2. The seven `scetlibHQ*` impact groups were not in `styles.nuisance_grouping["alphaS"]`,
  so grouped impacts/uncertainty plots would drop the HQ uncertainty, including in our benchmark fits. Fixed in
  a60ae3ab (container black/isort/flake8 clean, committed in-container), pushed to WMass/WRemnants
  `scetlib-ad-hq-names`, and replied on the PR. cmsmwbot's null test: no yield or uncertainty change.

### 2026-12-16 18:40
- job0210 finished muF slot 1 (5.3 h at 128 threads under load ~1100). Node load is now ~515 and slot 2 runs at
  ~2.9 h per pass, so the expected finish is ~00:30 12-17. Its own estimate, extrapolated from slot 1, says 04:32.
- #808: the full CI rerun is green (25 pass, 1 skipped). Marked READY for review (hodor runs now). Check-in
  scheduled for 20:39 (trig_01BrTuUESMGSYEB86Y8gRhdX).

### 2026-12-16 15:45
- Luca asked whether a bin can be split further. `prepare_cache.py --members LO:HI` builds a member-pair range, but
  member shards only merge if every process rebuilt bitwise-identical nominal rules: not true on Aug-2026 code, true
  on 683c31a, unchecked on our tree. `merge_shards` refuses otherwise, so a failure would be visible. Each piece
  also repeats the nominal stage. The big Slurm nodes are full (submit80 allocated; submit81-1 ~10 CPUs). Luca: keep
  the original plan, no reproducibility test. Lesson for the next build: give the lowest-qT bins 96-128 threads
  from the start.
- job0210 at 128 threads under load ~1100: ~6-7 h per muF-slot pass, so the cache is expected ~08:00 12-17.

### 2026-12-16 13:00
- [261216-chain-prep](261216-chain-prep/LOGBOOK.md) DONE: the L5 chain (correction → histmaker → card → model +
  softplus constraints + lattice + one prefit evaluation) passes end to end on partial caches; wiring tests only.
  - #808 open point 4 is CLOSED: `hq_blend` and `hq_blend_c` have Jacobian columns 7.3e-5 and 2.3e-6 of max (threshold
    1e-12). Only `tnp_b_qqDS` is exactly zero, and main already freezes it. The model fits 57 of 65 + 2 envelope.
  - v69 environment blocker: any `--lattice` fit segfaults unless XRootD loads before TF. Workaround
    `scripts/xrootd_first/sitecustomize.py`, no code change.
  - Helpers: `cache_to_theorycorr.py` (needs #808), `workflows/histmaker_unfolding.sh -e`, `fitterAD.sh --constraints
    --lattice`. Card: no usable helper (`fitter.sh` passes `--pdfUncFromCorr`, rejected by main), so Arne's setupRabbit
    command is used, with the correction NAMED so that its PDF/αs sidecars pair by name with the existing
    `..._FranksValsVars_CT18Z_N3p0LL_N2LO` ones.
  - Costs: correction ~190k CPU-s, 194 GB peak; histmaker 2-2.5 h.
  - Open for Luca: possible b-mass double counting (`--quarkMassCorr MiNNLO_Zbb`, `pdfMSHT20mb/mcrange`, `mb_up` next
    to the massive prediction; Arne's chain has the same); muon defaults main vs Arne; λ4_ν frozen as in Arne's Stage 24.

### 2026-12-16 11:15
- [261216-bench-builds](261216-bench-builds/LOGBOOK.md) DONE: all builds compiled and smoke-tested.
  - SCETlib F/M/P/H/MPH under `/work/submit/lavezzo/alphaS/bench-scetlib-<V>`: ctest fast 18/18 each.
  - rabbit `bench-rabbit-main` (cc42af60) and `bench-rabbit-gn` (main + #244/#251/#250, a8089e52).
  - WRemnants `bench-wrem` (main + #808) and `bench-wrem-gn` (+ #806).
  - !43/!47 are per-build Python overlays (`pyovl/py43`, `pyovl/py4347`), because !50 also edits `scetlib_tf.py`.
  - The 65 patch merges cleanly with !46 (different hunks). My "conflict" note was wrong.
  - On 10 HQ-cache bins, !43/!47/!49/!50 are bitwise to F and !46 is round-off only (Jacobian ≤ 8e-13, HVP ≤ 2.3e-11;
    HQ/NP/TNP columns bitwise or ≤ 3e-15). !46 commit 2 is fine with heavy quarks on these 10 bins.
  - rabbit suites green except a SIGTERM latency test that fails under node load (passes alone).
  - Hash updates: !50 is now c08b4519, #806 bc9ac1f6.
  - The fit trees have no `wremnants-data`, so L5 needs a data checkout; a symlinked submodule breaks wums
    meta-info (knowledge candidate).
- Decision (orchestrator): GN ladder on existing builds: G1 = F + py4347, G2 = M + py4347, G3 = MPH + py4347. G3 therefore
  includes !50 next to !46, so it is "everything", like E1 = MPH + py43. The per-call harness separates !46 from !50,
  so no extra F + !49 + !46 build is needed.

### 2026-12-16 09:27
- Check-in: node load ~1050 on 768 logical threads (other users). job0210 (48 threads) was in muF slot 2 at 26 %
  after 3.5 h; at that pace it finishes ~04:00 12-17. Restarted it at 128 threads (not 192, to avoid hogging an
  overloaded shared node); expected ~13-14 h → ~23:00 tonight. Lost 15 h of 48-thread progress. The mover will log
  one spurious "job0210 exited WITHOUT an npz". Restarted job0189 / job0084 are near the end of their first slot
  (~1.5 h per pass at 96/48 threads under this load).

### 2026-12-16 (late morning)
- [261216-percall-harness](261216-percall-harness/LOGBOOK.md) DONE: the harness times rabbit's own
  `loss_val_grad` / `_hessp` / `_hess` on a real Fitter with `SCETlibADParamModel`; it records wall, CPU-s, peak RSS,
  HVPs requested vs executed, and pins itself. Debugged on a 16-bin piece with a synthetic gen card; ALL numbers are
  DEBUG. Debug signal: the !43 file executed 61 of 119 requested HVPs (floor: 117), and post-fit Hessians 2 and 3
  cost 0 HVPs (floor: 55 each), with identical numbers. CPU-s per call is stable to 1 % while wall moved up to 47 %
  with node load. Two issues for L8:
  - the param model's default `threads=0` means `os.cpu_count()` = 768 regardless of taskset, and `fitterAD.sh`
    passes none, so every HARD-RULE fit must put `threads=128` in the model spec;
  - other users keep the HT siblings of any 128-core set 85-100 % busy, so disjointness from them cannot be
    guaranteed on submit82. Only 0-127 and 192-319 sit inside one NUMA node. → Luca.

### 2026-12-16 08:07
- job0063 (8 threads) started another `_fo_bilin_vjet_all` pass after its first took 10.2 h, with an ETA of 15-25 h,
  so it would finish after job0210. Restarted it at 96 threads (restarted job0189 does a pass in ~80 min at 96).
  The running mover will log one spurious "job0063 exited WITHOUT an npz" line: expected, ignore.
- Check-in scheduled for ~09:26 (trig_01GeHPjEdV5dTqc2UojkDCCF): once job0189/job0084 free their threads, decide
  whether to restart the critical-path job0210 (48 threads, own ETA ~00:35) at ~192 threads.

### 2026-12-16 07:40
- Luca: use the wait for job0210 (the critical-path bin, ETA ~00:35 tonight). Dispatched three workers:
  `261216-bench-builds` (L6), `261216-percall-harness` (L7 harness), `261216-chain-prep` (L5 commands, tested on a
  small cache, incl. #808 open point 4). All with ≤16 threads, capped OpenBLAS, the cache tree read-only.
- #808: CI had 1 failure, `w-analysis`, a NanoAOD read error on `/scratch/shared` (bot: infra, same as the nightly on
  main). Reran the failed jobs; mark ready after green (PR ready rule).

### 2026-12-16 (morning) — cache build: local queue done; low-qT tail; two own mistakes
- 04:03: dispatcher v2 finished all 217 jobs, 0 failures (thread cap works: ~15 threads per build). 220/231 shards.
- The 11 original qT [0, 0.5] bins were badly underestimated: each runs `build_fo_pdf_bilinear` over **3 muF slots**,
  and slot 1 alone took ~9.4 h (job0210, 48 threads) to ~10 h (job0189, 8 threads). Their own ETAs at 07:00 ran to
  00:35 tonight (job0210), 03:00 tomorrow (job0189) and ~38 h (job0168).
- **Mistake 2:** I edited `local_build.sh` (the OpenBLAS cap) while the 11 original bins' bash was still executing
  it. Bash reads scripts as it runs, so job0000's final `mv` died with "syntax error: unexpected end of file". Its
  npz was complete (same 10 keys as a reference shard) and was moved by hand → 221/231. A mover
  (`logs/local_dispatch/rescue_mover.sh`, log `rescue_mover.log`) does the same for the other originals as they
  finish. Restarts now run a frozen copy (`local_build_frozen_261216.sh`).
- 07:04: restarted the slow 8-thread bins with more threads (the fixed-order stages parallelise over nodes, per
  `knowledge/20_frameworks/scetlib_ad_cache_build_parallelism.md`): job0168 and job0189 at 96 threads, job0084 at 48.
  Lost: 13 h / 10 h / 4.6 h of 8-thread progress. Kept: job0210 (48 threads; a restart gains ~3 h at best) and the
  bins in muF slot 2/3. Expected critical path: job0210, ~00:35 tonight.


### 2026-12-15 (evening) — cache build: condor jobs did not match; local-dispatch incident
- 20:30-20:55: the 4-CPU/10 GB cache jobs did not match any slot (condor `-better-analyze`: only 1-CPU slots). Luca:
  build locally. 20:56: dispatcher v1 (`scripts/local_dispatch.sh`, 24 jobs × 8 threads) removed one IDLE condor job at
  a time and ran its bins locally.
- **Incident.** Every `prepare_cache.py` holds ~780 threads whatever `--threads` says (OpenBLAS default pool 768).
  With the 11 original local bins plus v1's jobs we hit the 32768 per-user thread ceiling. New builds died at start-up
  (`OpenBLAS blas_thread_init: pthread_create failed`), and v1 logged them as rc=0 because its exit-code check was
  broken. It went on pulling jobs: by 21:06 **all 220 condor jobs but one had been removed** and ~200 local starts had
  failed. Found at 21:26 (user threads 30488/32768): stopped v1 and killed its 17 surviving builds (~30 min of work
  each lost) to protect other sessions' jobs. Threads back to 13482. No shard was corrupted: the only shards are
  job0003 and job0020, both complete builds.
- Fix: `261215-cache-build/scripts/local_build.sh` now exports `OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=<threads>`.
  Dispatcher v2 builds from a job list (`logs/local_dispatch/missing_v2.txt`, 217 jobs, lowest qT first), never touches
  condor, counts success only if the shard file exists, and holds new starts while the user's thread count is above
  24000. Started 21:3x, 24 jobs × 8 threads. Untouched: the 11 original qT [0, 0.5] bins (running locally since ~18:00)
  and job0001 (the one condor job that started; still running on condor).
- Lesson for knowledge (big_memory_jobs / condor build): cap OpenBLAS threads in any parallel SCETlib build; never
  infer success from a backgrounded exit code.


### 2026-12-15
- The other session's HVP work is now scetlib-cms !50 (`hvp-fo-memo`, draft, b874b5a7 + fa8e5d41) on afaf4b08, so it
  is independent of !46. `git merge-tree` is clean against sigmaul, !46 and the baseline tree `s24-cache-build`. HVP
  reuse = !43 + !50.
- Luca: keep the 1e-3/0 precision; put the cache ahead of the MC production. `condor_prio -p 10 4049326`: every cache
  job is now JobPrio 10. The low-mass-DY MC jobs (clusters 3973468-71) sit at JobPrio ~ -1e5, so the cache jobs match
  first among our own jobs. The MC jobs were not touched.
- [261215-cache-build](261215-cache-build/LOGBOOK.md) DONE (prep + launch). The production cache `hq_btqt_s24_261215`
  is RUNNING (condor 4049326 + local qT [0, 0.5] bins). Tree: afaf4b08 + !40/!41/!42/!44 + local capacity commit
  25579f9e; ctest fast 18/18; the smoke shard has 65 parameters. Runcard differences from Arne: softplus set in the
  runcard (same function); 3 dead keys dropped. Differences from our standard: precision 1e-3/0 (Arne's) instead of
  1e-4/1e-8, and the NP anchor is FranksVals (Arne's; softplus equals the quadratic there). Open questions:
  - does the card reach the region where !42 changes numbers;
  - does any bin hit the !44 NNLS iteration cap.
  Wrapper problems: the default condor image `latest` is no longer v69 (resubmitted with `--image`); the HQ beam grids
  were written into `scetlib-cms/share`. Condor shares priority with ~8900 idle low-mass-DY MC production jobs on the
  same account (clusters 3973468-71).
- [261215-hq-name-bridge](261215-hq-name-bridge/LOGBOOK.md): draft PR WMass/WRemnants#808 (12f56654 on cccade8b),
  name bridge only: the 12 `hq_*` names get identity names, central 0, groups `scetlibHQ` (+ cs/cusp/beam/primary2/
  windows/matchingScales); σ=1 priors with no extra code. Local tests green, CI pending. Open points (in the PR body):
  `hq_tnp_ic` not mapped (CT18Z doesn't need it); `bottom_mass_tnp_*` runcard shifts are not anchored; the priors-off
  guard doesn't cover HQ; `hq_blend*` may be refused as inert if their derivative at 0 is exactly 0, which needs the
  real cache (L4) to test.
- Luca: kMaxParams = 65 as a local patch, don't spend time measuring it, get the cache built ASAP. Stopped
  `261215-kmaxparams` (no builds left running); the cache-build worker applies the patch and launches production after
  a 65-parameter 1-bin smoke test.
- [261215-repro-gap](261215-repro-gap/LOGBOOK.md) DONE. Plain afaf4b08 + main cccade8b cannot run Stage 23/24 yet,
  although all the SCETlib physics is upstream (MR39 HQ `bT_qT`, TNPs, `hq_blend*`/`hq_mum_*`, softplus via !48).
  Missing:
  - the HQ name bridge in WRemnants `params.rabbit_name` (KeyError on `hq_*`; hard blocker);
  - Arne's `HeavyQuarkSCETlibADParamModel` (massive / fixed massless reference), not upstream;
  - the 65th AD slot.
  His caches can't be reused (softplus stored only in setup, `np_model=tanh_2` in the runcard), so a new cache is
  needed. Registry sizes: Stage 22 = 61, windows only = 63, windows + mum = 65. HQ excludes QED ISR on sigmaul
  (581d6846), so the fit is QED-off. Arne's costs: cache ~17 h + 5 h pilot; MAIN 8.7 h at ~200 GiB; saturated 7.3 h.
- [261215-component-inventory](261215-component-inventory/LOGBOOK.md) DONE. The performance changes are SCETlib
  !42→!49, !46, the local unpushed `hvp-fo-memo`, !43→!47 and !44 (cache build only), rabbit #250 + #251 (on #244),
  and WRemnants #806. All merge cleanly onto afaf4b08 / rabbit main and none changes the rule format, so one v26
  cache serves every build. !45, !22 and `hq-matching-improvements` are physics changes and stay out. Risks:
  - !46 commit 2 has never been tested with heavy quarks on.
  - Arne's kMaxParams-65 patch does not apply to afaf4b08, and touches `ad_derivs_clad.cpp`, which !46 also edits.
  - Moving to rabbit main for #250/#251 changes the rabbit baseline from fdb007ca.
  Seven decisions for Luca are listed there.
- Opened at Luca's request, right after scetlib-cms !48 (softplus, afaf4b08) and WRemnants #807 (cccade8b)
  merged. Premise: Arne's Stage 22/23 setup should now be reproducible on `autodiff-sigmaul` + WRemnants `main`.
- What Arne's stages are (from `/work/submit/areimers/alphas/codex-scetlib-ad/scetlib_sigmaul_261026/`, readable
  now):
  - Stage 22: N3LL+NNLO massive `heavy_quark_selection = bT_qT`, lattice ASWZ, softplus all-Y with s=0.02 and hard
    constraints, 8 HQ TNPs.
  - Stage 23: Stage 22 plus `heavy_quark_blend_nuisances = yes` (windows `hq_blend`, `hq_blend_c`, floating) and
    `heavy_quark_mum_nuisances = yes` (`hq_mum_b/c` in the cache, frozen in the fit). MAIN took 8 h 39 min (7 h 02 min
    of minimisation, 1701 s for the post-fit Hessian). The projected saturated fit took 7 h 17 min.
  - Stage 24: Stage 23 with `hq_mum_b/c` floating. Running on Arne's side now, reusing the Stage 23 cache.
- First gap: Stage 23 needed a local SCETlib patch raising `kMaxParams` 64 → 65 (12 HQ coordinates in the
  registry; `23_hq_btqt_matching_windows/patches/ad_capacity_65.patch`). `autodiff-sigmaul` afaf4b08 is still at
  64, so windows plus scales cannot be built on sigmaul as-is. Stage 22 also carried local SCETlib and WRemnants
  patches (`22_.../data/minimal_patch_record.json`); how much of them is upstream now is the question of
  `261215-repro-gap`.
- Related prior work, not to redo: [ad-fit-speed](../ad-fit-speed/LOGBOOK.md) (HVPs are ~90 % of fit time;
  Gauss-Newton recipe and its second minimum; MR !43 memo), its replay task
  [261214-areimers-replay](../ad-fit-speed/261214-areimers-replay/LOGBOOK.md) (Arne's pinned Stage 14/22 builds;
  ACL list), [ad-fit-memory-footprint](../ad-fit-memory-footprint/LOGBOOK.md).

---

## Findings

1. Per call (CPU-s / F, real reco card, 128 pinned cores): !46 0.23-0.27 on every call; !49 is memory (192 → 56 GB),
   time ~0.9; !50 −8 % per HVP on top of !46; !43 skips calls (198 → 80 of 201 HVPs; post-fit Hessians 2-3 free).
   Bitwise to F except !46 at round-off ≤ 1.7e-13 — (evidence: 261217-percall-timings/LOGBOOK.md)
2. Full cold fit: E0 (F) 15.4 h / 7.06M CPU-s / 197 GB → E1 (MPH+!43) 4.0 h / 1.81M / 67 GB, same minimum
   (≤ 8e-7σ, α_s 2.4e-7σ, covariance/impacts ≤ 2e-6) — (evidence: 261218-timed-fits/LOGBOOK.md)
3. Gauss-Newton alone never converges with hard constraints (stalls 0.02-0.06 above; post-fit refuses); cold trust-
   krylov fails with or without (C²) walls — (evidence: 261219-gn-convergence, 261219-c2-walls)
4. Recipe GN(150-200) → warm exact trust-constr with full spectral preconditioning: minimisation 2724 s / 0.340M CPU-s
   vs E1 1.757M (5.2×), E0 6.355M (~18×), same minimum; the preconditioner alone 2.8×, GN 1.8× on top; cliff below
   ~150 — (evidence: 261219-recipe-retime/LOGBOOK.md)
5. Saturated ptll step: 9.35 h / 4.29M → 1.88 h / 0.853M CPU-s (5.0×), same result — (evidence:
   261219-saturated-subfit/LOGBOOK.md)
6. The slow tail is the curved, near-degenerate TMD valley (corr(λ2,δλ2) −0.997, softplus L2(0) ≈ 5e-8); interpretive,
   model-dependent — (evidence: 261219-gn-convergence, 261219-constraint-options; eigen-spectrum check not run)

---

## Open questions

- (fit strategy) The main cost looks like the curved, nearly degenerate TMD valley (corr(λ2, δλ2) = −0.997, λ4 near
  0): E1 spends ~65 % of its CPU there and GN's curvature fails there. A linear reparametrisation / preconditioning that
  decorrelates λ2 and δλ2 (e.g. λ2(Y_eff) and δλ2) could cut that for both exact and GN fits. Untested.

- (fit strategy) Lift the #807 C² wall refusal for softplus by giving the union row a scale (C² near the corner, per
  `261219-constraint-options`), and run nominal fits as walled trust-krylov (+ GN + exact tail) with a KKT check? Needs
  Luca (+ Arne).
- (physics, not chased) L2(0) ≈ 5e-8 at the minimum (TMD small-b turn-on off at Y=0), corr(λ2, δλ2) = -0.997: likely
  the source of the curved valley and GN's indefinite region.

- (physics, SCETlib) HQ window/matching-scale nuisances: AD θ=1 corresponds to a card factor √2, not 2 (card FD
  slopes = 2 × AD slopes). Which is intended for the unit prior? Needs a non-AD reference and a check on Arne's
  bbe517f. NaN edge at hq_mum_c = −2 (card factor 0.5) (`261217-cache-qualify`).

- (physics, not blocking the benchmark) The card keeps the PDF b/c-mass nuisances (`pdfMSHT20mb/mcrange`, `mb_up`,
  `--quarkMassCorr MiNNLO_Zbb`) next to SCETlib's massive resummation. Do they factorize from the HQ effects SCETlib
  includes, or double count? (Luca 12-16: not sure.)

- Configuration: windows on, matching scales on (Stage 24-like; needs 65 AD parameters) or windows only
  (Stage 23-fit-like, fits in 64 if the mum scales are dropped from the registry)?
- Baseline software: plain sigmaul + main, or sigmaul plus the bug-fix MRs (dwalter !40/!41/!42) as the floor?
- Reference for physics agreement: Arne's Stage 23 MAIN (reduced NLL 384.507873) is only a cross-check if our cache
  and card reproduce his inputs; otherwise our own baseline fit is the reference.

---

## Decisions

- 2026-12-20 — Recipe change in `workflows/fitterAD.sh`: DEFAULT = two-leg exact (cold exact ~40 it → warm exact
  with full spectral preconditioning; X40 was 2.8× faster than one cold leg); OPTION `--gauss-newton` = GN cold (cap
  200: flat vs 150, margin for other cards) → the same preconditioned exact leg; `--single-leg` restores the old
  behaviour — Luca (exact default, GN optional) / orchestrator (cap 200, N1 = 40).
- 2026-12-20 — No PR for the C² union-row code: no evidence it helps (the only test, cold walled trust-krylov,
  failed). It stays local and is mentioned in the summary — Luca ("only if numbers back it").
- 2026-12-20 — Write SUMMARY.tex now; knowledge write-up now, noting model dependence — Luca.

- 2026-12-19 — L8b reduced to two configs: F + precond (today's fitterAD default) vs MPH + !43 + precond; GN on the
  sub-fit not now (expected modest: warm start, same TMD valley) — Luca.

- 2026-12-19 — After A″: re-time the recipe under the HARD RULE (caps 100/150/200) + the exact→precond control (L8g).
  HOLD: the fitterAD recipe change, knowledge write-up, F+recipe, robustness starts, eigen-spectrum, L8b, scatter
  repeats — finish the study first — Luca.

- 2026-12-19 — No re-run of the full ladder for other minimisers: per-call gains are minimiser-independent (L7);
  only the call pattern changes (!43's rejected-step share, GN). Add ONE "before" fit for the walled setup (L8e:
  F exact, C² walls, trust-krylov) once D works; unconstrained krylov (CE/CG) stays a reference — Luca.

- 2026-12-19 — Walled trust-krylov is acceptable for the fits (with an endpoint check: wall penalty exactly 0 → it is
  the hard-constrained minimum). Use C² walls on ALL three conditions only (no 2/3 variant). With the union row scaled
  the #807 refusal goes. Test D (exact + GN, MPH, all-C² walls, trust-krylov) compares with E1/G3 (trust-constr hard)
  and CE/CG (trust-krylov, no constraints) — Luca.

- 2026-12-18 — L8 full fits: COLD start, the same start for all five; timed phases = minimisation, post-fit
  Hessian/covariance, impacts; the saturated sub-fit is left out of L8 and run afterwards as a separate table (L8b).
  Order G1, G2, G3, E1, E0, one at a time on cores 0-127 (THP off, membind 0), under `perf stat`, `threads=128` in
  the model spec — Luca (cold, saturated separate), orchestrator (order, pinning per `261217-percall-timings`).

- 2026-12-17 — L8 full fits run pinned on submit82 (HARD RULE pinning), variants compared in CPU-s, wall reported
  with node load; Slurm only if a big node is free when a fit starts (12-17: submit80 14 CPUs free, submit81-1 20,
  105 jobs pending). Optional later: one clean-wall rerun of the final configuration on a quiet node — Luca.

- 2026-12-16 — Card's PDF/αs sidecar pairing by name is irrelevant: the fit takes PDF and αs from the cache, not
  from templates — Luca. Muon settings = main defaults (`onnxReweight`/`sf`); λ4_ν frozen as in Arne's Stage 24 — Luca.

- 2026-12-16 — GN ladder = G1 F, G2 M, G3 MPH (each + py4347); G3 bundles !46 and !50, which the per-call timings separate. No extra F+!49+!46 build — Luca agreed.

- 2026-12-15 — Cache precision stays Arne's 1e-3/0 (not our 1e-4/1e-8): performance study, one shared cache — Luca.

- 2026-12-15 — **SCETlib baseline (one tree for the cache and every fit):** autodiff-sigmaul afaf4b08 (incl. softplus
  !48) + David's fixes !40, !41, !42 + !44 (rule-build speed-up; cache build only, kept everywhere for one tree) +
  the local kMaxParams = 65 patch. Rabbit = main. WRemnants = main + #808 (HQ name bridge) — Luca agreed.
- 2026-12-15 — **Groups** (by mechanism; supersedes the 12-15 grouping above): **Gauss-Newton** = !47 + rabbit
  #244/#251/#250 + WRemnants #806 (approximate curvature in minimisation; GN fits only; needs !43 underneath).
  **HVP reuse** = !43 (Python memo: fewer HVPs) + the other session's #3 (unused value dropped from each per-site
  HVP) and #2 (fixed-order Hessian columns reused at the same point) (cheaper HVPs); bitwise, every fit.
  **PDF derivatives** = !46 (PDF-member blend off the clad tape). **muF** = !49. Stacking constraints: !47 on !43;
  the other session's branch sits on !46, so HVP reuse comes after PDF derivatives in a stack — Luca agreed. (Update 12-15: it became !50 on afaf4b08, so HVP reuse can be measured without !46.)
- 2026-12-15 — HVP reuse is split in the per-call measurements only: !43 changes the NUMBER of HVPs (seen as HVP
  counts in fit logs), #2/#3 change the COST per HVP (seen per call). Full fits keep the group together — orchestrator
  proposal, see Log.
- 2026-12-15 — Timing HARD RULE (top of this logbook): pinned disjoint 128-physical-core sets, CPU-s next to wall, an alone-run interference check — Luca: "hugely important to have correct timing".

- 2026-12-15 — Configuration = windows + matching scales (Stage 24 physics: 8 HQ TNPs + `hq_blend*` + `hq_mum_*`,
  65 AD parameters) — Luca. Needs L2.
- 2026-12-15 — Standard chain (massive correction, main histmaker, plain `SCETlibADParamModel`), not Arne's
  normalised model; our own baseline fit is the reference — Luca.
- 2026-12-15 — QED ISR off (HQ and SCETlib QED exclude each other on sigmaul) — Luca: HQ only is what we test.
- 2026-12-15 — (superseded by the mechanism grouping above) Groups: GN = !43 + !47 + rabbit #244/#251/#250 + WRemnants #806; muF = !49; PDF derivatives = !46 +
  `hvp-fo-memo`. !43 also helps exact fits, so it is in E1 too. Floor = sigmaul + !40 + !41 + !42 (David's fixes;
  !42 put in the floor because !49 needs it and it is a fix) + rabbit main; !44 in every cache-building tree — Luca
  (groups, !44), orchestrator (!42 placement).
- 2026-12-15 — Matrix: per-call timings for each group alone and stacked; full fits only cumulative: exact E0/E1,
  GN ladder G1-G3 — Luca agreed.
- 2026-12-15 — Cache on condor with the lowest-qT bins locally — Luca.
