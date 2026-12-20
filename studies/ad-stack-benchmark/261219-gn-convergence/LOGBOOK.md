---
title: How to run Gauss-Newton to the exact minimum (GN convergence options)
slug: 261219-gn-convergence
study: ad-stack-benchmark
status: done          # active | done | paused | abandoned
created: 2026-12-19
updated: 2026-12-19
owner: study-worker
---

# How to run Gauss-Newton to the exact minimum (GN convergence options)

**Task:** The Gauss-Newton fits G1-G3 of `261218-timed-fits` stop at maxiter 600 with the trust-constr barrier stuck at 0.004, 0.05 above the exact minimum 367.13772. How should Gauss-Newton be run on this setup (MPH, real card, `--constraints --lattice`) to reach the exact minimum, and what does each option cost? Options: A = GN then a warm exact leg; B = GN with a small initial barrier (1e-3, 1e-4); C = no constraints, trust-krylov, GN and exact (reference, not equivalent).

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---

## START HERE (status as of 2026-12-19 13:50)

- **Answer:** only **A (GN then a warm EXACT trust-constr leg)** reaches the exact minimum: same point as E1 to
  6.5e-6 σ, loss equal to 2e-10. No GN-only variant converges: a smaller initial barrier (1e-3, 1e-4) moves the
  600-iteration endpoint from Δloss 0.053 to 0.022 / 0.019 but still stalls, with the trust radius at ~1e-2. The
  unconstrained trust-krylov reference (C) misses the minimum by a lot in both modes. G3 + A cost 1.46M CPU-s of
  minimisation against E1's 1.76M (−17 %). Most of A's cost is the same shallow-valley crawl E1 also pays, so a
  shorter GN leg (~150-200 iterations) should save more. Not tested.
- **Next action:** none for this task. The orchestrator decides: re-time G(short) → A under the HARD RULE.
- **Blocking on:** nothing.
- **Running:** nothing (all slot workers ended; CE and CG were stopped by me with SIGTERM, see Log).

---

## Log

<!-- Newest first. -->

### 2026-12-19
- 13:39 **CG stopped by me (SIGTERM, snapshot written, Exit 143)** after 557 iterations / 2887 s: loss 629.26
  (Δ = +262), still falling only ~0.1 per iteration. hq_mum_b 37.6 σ and λ4 23.6 σ from E1, α_s −10.5 σ (shift
  relative to E1, not a value), constraint rows all satisfied (0.105 / 1.96 / 3.25). GN, unconstrained, trust-krylov,
  cold, preconditioned with the GN Hessian at the anchor. It was nowhere near converging, so I stopped it rather
  than run the full 1500-iteration cap (~80 min more on 128 cores). (evidence: `logs/fit_CG.log`, `logs/analyze_all.json`)
- 13:28 **A done: converged.** Exact trust-constr on E1's stack (MPH + py43, rabbit main), warm from G3's converged
  snapshot. Status 2 (xtol) after 84 iterations; exit 0. Loss 367.1377217726 (E1 367.1377217728); max |Δx|/σ_E1 = 6.5e-6;
  constraint values = E1's to 5 digits. Reached E1's loss to 1e-8 at iteration 56 (7918 s); iterations 58-84 are an
  xtol tail at optimality ~1e-6 (1480 s). minimize 9399 s / 1.12M CPU-s (S2 cross-NUMA, node load ~400). 1016
  executed HVPs (E1: 2032), 157 LG replays. (evidence: `logs/fit_A.log`, `logs/analyze_A.json`)
- Status-file quirk: S0 also logged "END rc=0 result present", although `slot.sh` had been edited before S0's loop
  started (bash had evidently already parsed it). `logs/status.txt` END lines are therefore NOT exit codes; the real
  exits are in `logs/analyze_all.json` ("exit", from time_v.txt): A 0, B1 0, B2 0, CE 143 (SIGTERM), CG 143 (SIGTERM).
- `scripts/minimize_cpu.py` gives CPU-s inside the minimisation window (perf task-clock) → `logs/minimize_cpu.txt`;
  `scripts/plot_convergence.py` → `convergence_loss.png`.
- 13:01 **CE stopped by me (SIGTERM to its rabbit PID 3130170; snapshot "signal-SIGTERM" written; time_v Exit 143).**
  Exact, unconstrained, trust-krylov, cold full-scope spectral preconditioner (fitterAD's non-constraints main call;
  the reference Hessian at the anchor had 17 negative eigenvalues, κ 1.1e5). After 213 iterations / 3.2 h of
  minimisation it sat at loss 369.27635 (Δ = +2.139) and had stopped moving: the last iterations took 400-1240 s each
  (1381 executed HVPs in total, ~100-190 per late iteration) for loss changes of 1e-5. End point: physical λ2 = −1.27
  (E1: −0.257), i.e. deep in the softplus floor where the effective L2 = s·softplus(…) → 0 and the λ2 direction is
  flat; 1.99 σ from E1 in λ2, α_s 0.14 σ. All three domain rows still satisfied (0.092 / 0.0166 / 0.83). It did not
  wander to λ2_nu < 0 (the AD cache region that is not trusted). Not a converged result. (evidence:
  `logs/fit_CE.log`, `logs/analyze_CE.json`)
- 12:50 **B2 done (GN, initial barrier 1e-4): not converged.** maxiter 600, loss 367.15629 (Δ = +0.0186), barrier
  2e-5 at the end (1e-4 until it 219), optimality 0.135, trust radius ~1e-2; exit 0. α_s 0.010 σ, max 0.41 σ (λ2).
  minimize 3357 s on S0 (0-127, node 0, 5.6 s/it, node load ~385). Loss at it 100/200/300/400/500: B2 367.549 /
  .224 / .198 / .189 / .173; B1 367.514 / .214 / .196 / .185 / .172; G3 367.505 / .237 / .208 / .200 / .196.
  **A 10-50× smaller initial barrier buys only ~0.02-0.03 of loss in 600 iterations, and B1 ≈ B2**: the barrier is
  not what holds GN; the GN step itself is (trust radius collapsed to ~1e-2 in all three). (evidence:
  `logs/fit_B2.log`, `logs/analyze_B2.json`)
- 12:50 CG started on S0 (0-127).
- 11:52 E0 finished (queue done 11:50); S0 (0-127, node 0) opened and started **B2**. Orchestrator heads-up (perf stat
  -I always exits 0; real exit = `Exit status:` in time_v.txt): already handled here — `slot.sh` was changed at 09:37 to
  log time_v's Exit status (S0 runs the new text; S1/S2's running loops still print the old "rc=0 result present" line,
  so for A and CE read time_v.txt). B1: `Exit status: 0`, no traceback, fitresults written at the end (10:50). These
  runs have no post-fit (`--noHessian --noEDM`), so the face_held_covariance crash of G1-G3 cannot occur here.
- Context, E1's own trajectory (barrier column of its log): 0.1 → 0.02 (it 42) → 0.004 (47) → 8e-4 (70), then 71
  iterations at 8e-4 crawling 367.163 → 367.142, then 1.3e-6 by it 149. So the exact fit ALSO spent ~half its
  iterations (≈ 6800 s of 13875) in the same shallow λ2-δλ2-λ4 valley, held by the barrier: the TMD large-b row sits at
  slack 0.0135 at the minimum, so μ/slack is a sizeable force along exactly that valley until μ ≲ 1e-4.
- 10:50 **B1 done (GN, initial barrier 1e-3): not converged.** maxiter 600 (status 0), loss 367.15933 (Δ = +0.0216 vs
  367.13772), optimality 0.092, barrier 2e-4 at the end (1e-3 until it ~250, then one ×0.2 step), trust radius pinned at
  ~1e-2 for the last ~300 iterations. Endpoint: α_s 0.008 σ from E1, max 0.42 σ (λ2, then δλ2 0.41 σ, λ4 0.22 σ),
  no face active (slacks 0.092 / 0.031 / 12.1). minimize 4374 s (7.3 s/it: S2 = cross-NUMA, node load ~420, vs G3's
  4.8 s/it alone), 63 GB. (evidence: `logs/fit_B1.log`, `logs/analyze_B1.json`)
- 10:50 A started on S2: rabbit's warm start put the barrier at 1e-9 (no face near: the start's central path) — i.e.
  the warm start already removes the barrier problem by itself.
- Context for G3 (from `scripts/analyze.py` on G3's converged snapshot): G3's endpoint is 1.09 σ (λ2) / 1.01 σ (δλ2) /
  0.44 σ (λ4) from E1, α_s ≈ 0 σ; the 0.053 loss gap is a shallow valley in the TMD λ2-δλ2 direction.
- `scripts/analyze.py` recomputes the three NPDomainConstraints values from the physical λ (unit reparam: anchor +
  width·θ, FranksVals anchor) and reproduces E1's and G3's logged constraint_values to all printed digits; used for C.
- 09:35 setup and launch.
  - Scripts (`scripts/`): `runs.sh` (run table), `fit_incontainer.sh` (environment = `261218-timed-fits` recipe:
    same shim + counters, THP off, perf stat -I 10 s, time -v; rabbit command = fitterAD.sh's main call WITHOUT the
    post-fit, i.e. no `-m Project`/impacts/hists, and `--noHessian --noEDM`: this task measures minimisation only),
    `slot.sh` (one worker per disjoint 128-physical-core set, pops run labels from `logs/pending.txt`).
  - Slots: S1 = cores 192-319 (NUMA node 1, `--membind=1`); S2 = 128-191 + 320-383 (64 cores on each node,
    `--interleave=0,1`, so S2 timings carry a cross-NUMA penalty); S0 = 0-127 (node 0, `--membind=0`), opens only
    after `261218-timed-fits` logs "E0: END" (E0 still minimising at 09:35, iteration 107, barrier 6.4e-6).
  - Node at launch: load 137 (mostly E0), MemFree node0 32 GB / node1 3 GB, but 454 / 465 GB Inactive(file) page
    cache (reclaimable), swap 133/139 GB used (other users).
- 09:37 **A try 1 failed at load**: `fitresults_G3.hdf5` holds only `meta`: **G3's own post-fit crashed** (exit 1, after
  the minimisation) with `face_held_covariance: no constraint is active and the loss Hessian is not positive definite
  on the floating parameters: this is not a minimum.` So the exact Hessian at G3's endpoint is indefinite. (The
  261218 queue logged "result present" because rabbit creates the file at start.) A now starts from
  `G3/snapshot_fitresults_G3.hdf5` (the "converged" snapshot written at the end of G3's minimisation, keys parms/x =
  full vector). Failed try kept in `/ceph/.../261219_gn_convergence/_failed/`. Re-queued A first.

---

## Result

**What was compared, and the caveats first.**
- All runs use the same card, cache and SCETlib build (MPH) and the same model spec as the L8 fits
  (`261218-timed-fits`): real data, blinded, `--lattice`, `--freezeParameters lambda4_nu`, `threads=128`.
- They are **minimisation only**: fitterAD's main call without the post-fit, plus `--noHessian --noEDM`. A
  converged point is identified by its loss and position relative to E1's minimum (367.1377217728, `gtol` exit;
  E0 lands on the same loss), not by an EDM.
- "Δloss" = final loss − 367.13772. "max |Δx|/σ" = the largest parameter distance from E1's minimum in units of E1's
  post-fit σ.
- **Timings are secondary and not HARD-RULE comparable.** Only B2 and CG ran on cores 0-127 (NUMA node 0). B1 and A
  ran on 128-191 + 320-383, which spans both NUMA nodes (interleaved memory). CE ran on 192-319 (node 1). The node load
  was 380-440 throughout: our 2-3 fits plus other users' unpinned jobs. E1 and G3 ran alone on 0-127 at load ~130. The
  same GN iteration took 4.8 s in G3, 5.6 s in B2 and 7.3 s in B1. So compare CPU-s, iteration counts and HVP counts,
  and read wall times as upper bounds.
- **C (no constraints) is a reference, not an equivalent fit.** It drops the physical-domain rows and uses
  trust-krylov with fitterAD's cold full-scope spectral preconditioner. CE and CG were stopped by me (SIGTERM) once
  they had clearly stalled, so their rows are "where it was", not converged ends.

| run | what | converged? | iterations | minimise wall / CPU | Δloss vs 367.13772 | end barrier | max \|Δx\|/σ_E1 (α_s) |
|---|---|---|---|---|---|---|---|
| E1 (ref, L8) | exact, cold | yes (gtol) | 151 | 13874 s / 1.756M | 0 (2e-6) | 1.3e-6 | 0 |
| G3 (L8) | GN, cold, barrier0 0.1 | no (maxiter) | 600 | 2890 s / 0.343M | +0.0532 | 4e-3 | 1.09 λ2 (−0.012) |
| **A** | exact, warm from G3's end | **yes (xtol; E1's min to 1e-8 at it 56)** | 84 | 9399 s / 1.122M | **−2e-10 vs E1** | 2e-10 | **6.5e-6** (1e-6) |
| G3 + A | total | yes | 600 + 84 | 12289 s / **1.465M** | — | — | — |
| B1 | GN, cold, barrier0 1e-3 | no (maxiter) | 600 | 4373 s / 0.501M | +0.0216 | 2e-4 | 0.42 λ2 (0.008) |
| B2 | GN, cold, barrier0 1e-4 | no (maxiter) | 600 | 3356 s / 0.377M | +0.0186 | 2e-5 | 0.41 λ2 (0.010) |
| CE | exact, no constraints, trust-krylov | no, stalled (stopped) | 213 | 11344 s / 1.341M | +2.139 | — | 1.99 λ2 (0.14) |
| CG | GN, no constraints, trust-krylov | no, far (stopped) | 557 | 2887 s / 0.337M | +262.1 | — | 37.6 hq_mum_b (−10.5) |

Takeaway: only GN → exact reaches the minimum. The barrier knob does not rescue GN, and dropping the constraints
does not help either.

Further numbers (source `logs/analyze_all.json`):
- Peak RSS 60-65 GB for every run.
- SCETlib calls (LG replays / executed HVPs): E1 187 / 2032; G3 702 / 56 (all 56 in its crashed post-fit Hessian);
  A 157 / 1016; B1 743 / 0; B2 708 / 0; CE 252 / 1381; CG 599 / 0.
- Constraint rows at the end (λ2_nu ≥ 0 / TMD large-b cubic / TMD all-Y):
  - E1: 0.0935 / 0.0135 / 7.39; A identical.
  - G3: 0.092 / 0.049 / 18.9; B1: 0.092 / 0.031 / 12.1; B2: 0.093 / 0.029 / 11.9.
  - CE: 0.092 / 0.017 / 0.83; CG: 0.105 / 1.96 / 3.25.
- No run ends on a face. No C run wandered to λ2_nu < 0, where the AD cache is not trusted.

![loss minus E1's minimum vs iteration (left) and vs cumulative minimisation CPU-s (right) for E1, G3, B1, B2 and G3 then A](convergence_loss.png)

*Left:* GN (blue/orange/red) gets within ~0.05-0.1 of the minimum in ~150 iterations and then flattens whatever the
initial barrier. The exact leg A (purple, after G3's 600) drops to E1's minimum in ~56 iterations. *Right:* the same
curves against CPU-s. **Caveat (in the plot title too): each run's CPU-s comes from different node conditions.**
GN reaches Δloss ≈ 0.05 at ~0.2-0.3M CPU-s, where E1 needs ~0.6M. From Δloss ≈ 0.05 down, A and E1 pay about the
same (~1.1M CPU-s): it is the same crawl along the same valley.

**Physics read.**
- The 0.02-0.05 left by GN lies in the TMD shape directions λ2 / δλ2 / λ4 (G3's end is 1.1 σ off in λ2 and 1.0 σ in
  δλ2; B1/B2's ~0.4 σ). α_s is unaffected (≤ 0.012 σ). Those directions are coupled by the TMD large-b row, whose
  slack at the minimum is only 0.0135.
- Two mechanisms make this valley slow:
  1. The interior-point barrier. E1 itself spent 71 iterations at μ = 8e-4 crawling from 367.163 to 367.142, because
     μ/slack is a sizeable force along exactly that direction.
  2. The Gauss-Newton curvature is wrong there. At G3's end the exact loss Hessian is indefinite; G3's own post-fit
     crashed with "not positive definite … not a minimum". GN drops the Σ_k (∂L/∂y_k)·∂²y_k term, which evidently
     matters in the TMD shape directions. Its quadratic model then mispredicts, the trust radius shrinks to ~1e-2,
     and the fit crawls whatever the barrier.
- B1 ≈ B2 shows that (2) dominates for GN. A started at barrier 1e-9 (rabbit's warm start sets it from the start's
  central path), which removes (1), and its exact curvature handles (2).
- C confirms the constraints are not the obstacle:
  - Unconstrained, the exact fit drifts into the softplus floor (physical λ2 = −1.27, effective L2 → 0), where λ2 is
    flat, and stalls 2.1 above the minimum.
  - Unconstrained GN is still 262 above the minimum after 557 iterations.
  - So the hard constraints are not what makes this likelihood hard. The flat, non-GN-like TMD sector is.

**Recommendation.** Run Gauss-Newton as the first leg only, then an exact trust-constr leg warm-started from GN's full
vector. This is A, and the existing `fitterAD.sh --gauss-newton` structure with the second call minimising instead of
`--noFit`. Do not tune the GN barrier: 1e-3 and 1e-4 do not converge.
- On this setup, G3 (600 iterations) + A costs 1.46M CPU-s against E1's 1.76M (−17 %, with A run under worse
  conditions).
- The figure suggests a cheaper split: GN's gain is spent by ~150-200 iterations (~0.15-0.2M CPU-s). Capping the GN
  leg there should bring the total to ~1.3M CPU-s (~−25 %). Not tested.
- To be re-timed under the HARD RULE before it is quoted.

---

## Findings

1. GN (approximate curvature) under trust-constr + hard NPDomainConstraints does not converge on the HQ s24 card: 600
   iterations leave Δloss 0.019-0.053, independent of the initial barrier (0.1 / 1e-3 / 1e-4); trust radius collapses
   to ~1e-2. (evidence: `logs/analyze_all.json`, `convergence_loss.png`)
2. GN → warm exact trust-constr (rabbit warm start, barrier 1e-9) reaches E1's minimum exactly (6.5e-6 σ) in 56-84
   exact iterations; total minimisation CPU −17 % vs the cold exact fit. (evidence: `logs/fit_A.log`)
3. The exact Hessian at the GN endpoint is indefinite (G3's post-fit face_held_covariance crash), i.e. a GN-stalled
   point is not a minimum and must not be post-fitted. (evidence: `261218-timed-fits/logs/fit_G3.log`, Log 09:37)
4. The cold exact fit spends ~65 % of its CPU in the same shallow TMD λ2/δλ2/λ4 valley (barrier 8e-4 plateau,
   E1 it 70-141). (evidence: E1 log, Log entry 11:52)
5. Unconstrained trust-krylov (fitterAD's cold-preconditioned non-constraints call) is not a usable reference here:
   exact stalls 2.1 above the minimum in the softplus λ2 floor, GN is 262 above after 557 it. (evidence: `logs/fit_CE.log`, `logs/fit_CG.log`)
6. Knowledge candidate (rabbit_minimizer_tolerances.md): "a smaller initial barrier does not rescue a GN leg; use GN
   only as a first leg followed by a warm exact leg".

---

## Open questions

- Optimal GN leg length before the exact leg (e.g. `--minimizerMaxiter 150-200` on the GN call): expected ~−25 %
  vs E1, untested. Also whether an exact leg warm-started from the GN end with gtol 1e-5 (warm-leg setting) would cut
  A's 27-iteration xtol tail (~1500 s) without moving the point.
- Whether `fitterAD.sh --gauss-newton` should run its second call as a warm minimisation instead of `--noFit`: as it
  stands, it would post-fit a non-minimum and crash like G1-G3 (code change, not done here).
- Why GN's curvature is so wrong in the TMD shape directions here (large data-model residual weight on
  ∂²σ/∂λ² in the softplus region?); not chased.
