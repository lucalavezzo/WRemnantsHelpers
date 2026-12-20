---
title: GN endpoint + preconditioned exact leg (A′)
slug: 261219-gn-precond
study: ad-stack-benchmark
status: done          # active | done | paused | abandoned
created: 2026-12-19
updated: 2026-12-19
owner: study-worker
---

# GN endpoint + preconditioned exact leg (A′)

**Task:** Does full-scope spectral preconditioning of the warm exact trust-constr leg (A′ = G3 GN endpoint → exact trust-constr + `--precondition` full scope) cut the cost of the exact leg vs test A (84 it, 1.12M CPU-s), and does it still converge to E1's minimum (loss 367.13772)?

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---

## START HERE (status as of 2026-12-19 16:00)

- **Answer:** yes, on both counts. With full-scope spectral preconditioning the warm exact leg from G3's endpoint (A′)
  reaches E1's minimum (Δloss −5e-11, max |Δx| 7.4e-6 σ) in 34 iterations and 0.208M CPU-s, reference Hessian
  included, against 84 iterations and 1.12M CPU-s for the unpreconditioned leg A (5.4× cheaper). The indefinite
  reference Hessian is not a problem: the transform uses |Λ|. A GN leg capped at 200 iterations followed by the same
  preconditioned exact leg (A″) also lands on E1's minimum and costs **0.358M CPU-s in total, against 1.757M for E1
  (4.9× cheaper, −80 %)**. Timings come from a node that was not under HARD-RULE conditions (see Result).
- **Next action:** none for this task. The orchestrator decides whether to re-time G200 → A″ under the HARD RULE
  (alone, 0-127) and whether to adopt it as the recipe; `fitterAD.sh --gauss-newton`'s second call needs to become a
  warm preconditioned minimisation (a code change, not done here).
- **Blocking on:** nothing.
- **Running:** nothing (slots S0/S1 ended; Ap, G200 and App all exited 0 in time_v.txt).

---

## Log

<!-- Newest first. What was tried, what happened, why — with an evidence path. -->

### 2026-12-19
- 15:55 Analysis: `logs/analyze_Ap_G200.json`, `logs/analyze_App.json` (`scripts/analyze.py`, copied from
  261219-gn-convergence with the run directory changed), `logs/minimize_cpu.txt` (`scripts/minimize_cpu.py`: leg CPU
  now counted from "Perform iterative fit", so it includes the preconditioner's reference Hessian), plot
  `convergence_precond.png` (`scripts/plot_convergence.py`).
- 15:44 **App DONE, converged.** `gtol` (status 1) at iteration 28 (32 loss+grad); Exit status 0. Loss 367.1377217726511
  (−1.5e-10 vs E1); max |Δx|/σ 7.0e-6 (λ4), α_s −5.6e-7 σ; constraint values = E1's; optimality 5.3e-7 frame,
  2.9e-5 physical. Leg 1792 s / 226.7k CPU-s (reference Hessian 398 s / 50.5k). 45 LG replays / 233 executed HVPs.
  Node load 130-250 (other users). (evidence: `logs/fit_App.log`, `logs/analyze_App.json`)
- 15:21 **App started minimising** (S1, cores 192-319, membind 1; launched 15:12 on S1 as soon as G200 ended, while
  Ap was finishing on S0). Reference Hessian at G200's end: 391.8 s, eigenvalues [0.00923, 1.42e4], **0 negative**,
  κ 1.54e6 → 1. Warm-start barrier 1e-9. Start loss 367.23700 (+0.0993). (evidence: `logs/fit_App.log`)
- 15:13 **Ap DONE, converged.** `gtol` termination (status 1) at iteration 34 (48 loss+grad); time_v Exit status 0.
  Final loss 367.1377217727515 (E1 367.1377217728: −5e-11); max |Δx|/σ_E1 7.4e-6 (λ4), α_s −1.7e-7 σ; constraint
  values = E1's (0.09349 / 0.01347 / 7.387); optimality 7.8e-7 in the whitened frame, 5.1e-5 physical. Loss within
  5e-9 of E1's at iteration 26 (1078 s of minimise). Leg (reference Hessian + minimise) 1675 s wall / **208k CPU-s**
  (reference Hessian 409 s / 51.5k; minimise 1266 s / 156.8k); A: 9397 s / 1.122M. SCETlib calls: 67 LG replays /
  199 executed HVPs (A 157 / 1016). Peak RSS 62 GB. Node load rose from 9 to ~250 (other users) during the run.
  (evidence: `logs/fit_Ap.log`, `logs/analyze_Ap_G200.json`, `logs/minimize_cpu.txt`)
- 15:03 **G200 DONE** (maxiter 200, Exit 0): loss 367.23700 (+0.0993), barrier still 0.1, optimality 0.37; 1.02 σ off
  in λ4 (λ2 0.96, δλ2 0.90, hq_mum_c 0.92), α_s 0.010 σ. 1092 s / 130.9k CPU-s (G3's first 200 iterations alone:
  ~1040 s).
- 15:00 **Ap reference Hessian built** (exact Hessian at G3's endpoint, 401.9 s): 3732 parameters, eigenvalues in
  [−0.16, 1.42e4], **2 negative, 0 floored**; κ 1.26e6 → 1 (by construction under |Λ|). Iteration 0 loss 367.19091
  (= G3's end, +0.0532), barrier 1e-9 (warm start), optimality 1.38e-2. (evidence: `logs/fit_Ap.log` l.107-116)
- 14:57 **G200 follows G3's path bitwise** (loss at it 10/30/60 identical to 16 digits), so its it-200 endpoint is
  G3's iterate 200. Per-iteration time 4.4-4.6 s vs G3's 4.2 s alone at the same iterations: ~5 % interference from
  running Ap concurrently on the other NUMA node. (evidence: `logs/fit_G200.log`, `../261218-timed-fits/logs/fit_G3.log`)
- 14:44 launched (scripts copied from `261219-gn-convergence`, same environment recipe: THP off, numactl membind, perf
  stat -I 10 s, `/usr/bin/time -v`; minimisation only, `--noHessian --noEDM`):
  - **Ap** = A + `--precondition --preconditionParams '.*' --preconditionBlocks none --preconditionTransform spectral`
    (warm from `261218_timed_fits/G3/snapshot_fitresults_G3.hdf5`, `--minimizerWarmStart auto`, rabbit main cc42af6 in
    `bench-wrem`, MPH + py43; gtol 1e-6 / xtol 1e-10 / barrierTol 1e-9 / maxiter 600 as A). Slot S0 = cores 0-127,
    `--membind=0`. Node load at start 9 (quiet), MemFree 415 / 310 GB.
  - **G200** = G3 cold (GN, `--minimizerParamModelCurvature approximate`, `bench-wrem-gn` a8089e5, MPH + py4347) with
    `--minimizerMaxiter 200`. Slot S1 = cores 192-319, `--membind=1` (NUMA node 1, so not the same cores as Ap; run
    concurrently to save wall time, the GN leg's timing is checked against G3 alone above).
  - Plan: App = Ap's settings warm from G200's end, on S0 after Ap.
- 14:40 **Step 1, code check** (`bench-wrem/rabbit` cc42af6 `rabbit/preconditioner.py::_factorise_spectral`,
  `fitter.py::_reference_matrix`): the reference matrix defaults to the exact Hessian at the start point
  (`--preconditionFrom hessian`). Spectral whitening factorises |H| = Q|Λ|Q^T: **absolute values, not clipping, no
  shift, no refusal**; eigenvalues with |λ| < eps·m·max|λ| are floored to that value (numerical rank cutoff);
  Cholesky of |H| failing → block skipped with a warning. Negative directions keep their sign in the whitened
  frame (H maps to its signature). So an indefinite reference at G3's end is fine; no need to start from a point
  inside A. `bench-rabbit-gn` (a8089e5) has the identical `_factorise_spectral` (diffed); it is not used by the exact leg anyway.
---

## Result

**Caveats first.**
- All runs are **minimisation only** (fitterAD's main call without the post-fit, plus `--noHessian --noEDM`), on the
  same card, cache, SCETlib build (MPH) and model spec as the L8 fits: real data, blinded, `--constraints --lattice`,
  `--freezeParameters lambda4_nu`, `threads=128`. Convergence is judged by the loss and position relative to E1's
  minimum (367.1377217728, the cold exact fit of `261218-timed-fits`), not by an EDM.
- Under `--precondition` scipy's gtol is tested in the whitened frame. Both preconditioned legs stopped on gtol 1e-6
  (the A setting, not loosened) with physical optimality 3-5e-5, and both sit at E1's loss to 2e-10. So the frame
  did not cause an early stop here.
- **Timings are not HARD-RULE clean.** Ap ran on cores 0-127 (NUMA node 0, `--membind=0`) and G200 / App on 192-319
  (node 1, `--membind=1`). G200 ran at the same time as Ap. The node load went from 9 at launch to 130-250, from
  other users. A (the unpreconditioned reference) ran cross-NUMA at load ~400, and E1 / G3 ran alone on 0-127 at load
  ~130. G200 retraces G3 bitwise (same loss to 16 digits at every iteration) and was 5 % slower per iteration than G3
  alone, which gives a scale for the condition differences. The 5× effects below are far beyond that, but compare
  CPU-s and iteration counts, and read wall times as indicative.
- "Leg" CPU-s for a preconditioned run **includes the reference Hessian** (the dense exact Hessian at the start point
  that the transform is built from: ~400 s / ~51k CPU-s each time).

**Names.** A = exact trust-constr, warm from G3's 600-iteration GN endpoint, unpreconditioned (`261219-gn-convergence`).
A′ (run label `Ap`) = A plus `--precondition --preconditionParams '.*' --preconditionBlocks none
--preconditionTransform spectral`, nothing else changed. G200 = G3's cold GN fit capped at `--minimizerMaxiter 200`.
A″ (run label `App`) = A′'s settings warm from G200's endpoint. Δloss = final loss − 367.1377217728;
max |Δx|/σ = the largest parameter distance from E1's minimum in E1's post-fit σ.

**Step 1: how the transform treats an indefinite reference Hessian.** rabbit (`bench-wrem/rabbit` cc42af6, the E1
tree; `bench-rabbit-gn` has the same code) builds the reference from the exact Hessian at the start point and whitens
with the Cholesky of |H| = Q|Λ|Qᵀ. It takes **absolute values**: no clipping, no shift, no refusal. Eigenvalues below
the numerical-rank cutoff eps·m·max|λ| are floored. Negative directions keep their sign in the new frame. At G3's end
the Hessian had 2 negative eigenvalues (range [−0.16, 1.42e4], κ 1.26e6) and 0 floored, so A′ could start right there.
At G200's end it was positive definite ([0.0092, 1.42e4]).

| run | start | converged? | iterations | leg wall / CPU-s | Δloss | max \|Δx\|/σ (param; α_s) | executed HVPs / LG replays |
|---|---|---|---|---|---|---|---|
| E1 (ref) | cold | yes (gtol) | 151 | 13875 s / 1.757M | 0 | 0 | 2032 / 187 |
| A | G3 end | yes (xtol) | 84 | 9397 s / 1.122M | −2e-10 | 6.5e-6 | 1016 / 157 |
| **A′** | G3 end | **yes (gtol)** | **34** | **1675 s / 0.208M** | **−5e-11** | **7.4e-6** (λ4; 1.7e-7) | 199 / 67 |
| G200 | cold | no (maxiter 200) | 200 | 1092 s / 0.131M | +0.0993 | 1.02 (λ4; 0.010) | 0 / 253 |
| **A″** | G200 end | **yes (gtol)** | **28** | **1792 s / 0.227M** | **−1.5e-10** | **7.0e-6** (λ4; 5.6e-7) | 233 / 45 |

All exits: time_v `Exit status: 0`. Constraint values at the end of A′ and A″ equal E1's (0.09349 / 0.01347 /
7.387); no face is active. Peak RSS 62 GB. Takeaway: preconditioning cuts the exact leg 5.4× in CPU-s, 2.5× in
iterations and 5× in executed HVPs, and lands on the same point.

**Totals against the cold exact fit (minimisation CPU-s):**

| recipe | GN leg | exact leg | total | vs E1 (1.757M) |
|---|---|---|---|---|
| G3 → A (no precond) | 0.344M | 1.122M | 1.466M | −17 % |
| G3 → A′ | 0.344M | 0.208M | 0.552M | −69 % (3.2×) |
| **G200 → A″** | 0.131M | 0.227M | **0.358M** | **−80 % (4.9×)** |

Takeaway: a 200-iteration GN leg is enough. Its endpoint is further from the minimum (+0.099 against G3's +0.053),
but the preconditioned exact leg closes that gap in about the same effort. The 400 GN iterations G3 spends beyond 200
buy nothing.

![loss minus E1's minimum vs iteration (left) and vs cumulative CPU-s (right): E1, G3, G3 then A, G3 then A', G200 then A''](convergence_precond.png)

*Left:* the preconditioned legs drop from the GN plateau to E1's minimum in ~25 iterations; A needs ~56. *Right:*
the same against CPU-s (warm legs include the reference Hessian). **Caveat: the CPU-s of each run come from
different node conditions (see above).** Reaching Δloss ≤ 1e-4 takes E1 1.56M CPU-s (it 138), A 0.86M (it 52),
A′ 0.16M (it 23) and A″ 0.16M (it 21).

**Physics read.** What remains after GN is a short, strongly correlated, curved valley in the TMD shape parameters
(λ2 / δλ2 / λ4: GN ends ~1 σ off in each, α_s ≤ 0.012 σ). It has κ ~1e6 and, at G3's end, two directions of
negative curvature. Unpreconditioned trust-constr crawls along it because its trust region is spherical in the raw
parameters. Whitening with |H| taken at the start makes the valley round, so the exact steps go along it directly. The
curvature drifts little over the ~1 σ still to go, so a transform built once at the start stays good to the end:
there is no stale-curvature tail of the kind the saturated sub-fits showed. This matches the knowledge note's warm-leg
rule (precondition warm legs, never cold ones). It extends that rule to the GN → exact hand-off, including a start
whose Hessian is indefinite. α_s does not move at any stage: the speed-up does not change the result, only what it
costs to reach it.

---

## Findings

1. rabbit's spectral preconditioner takes |Λ| of the exact reference Hessian (numerical-rank floor; no clip, shift or
   refusal), so a warm leg can start at an indefinite point such as a GN endpoint. (evidence:
   `bench-wrem/rabbit/rabbit/preconditioner.py::_factorise_spectral`; `logs/fit_Ap.log` "2 negative, 0 floored")
2. A warm exact trust-constr leg with full-scope spectral preconditioning, started at a GN endpoint, reaches the cold
   exact minimum (≤ 7.4e-6 σ, |Δloss| ≤ 2e-10) at 5.4× less CPU than the same leg unpreconditioned (0.208M vs 1.122M,
   34 vs 84 iterations). (evidence: `logs/analyze_Ap_G200.json`, `logs/minimize_cpu.txt`)
3. GN capped at 200 iterations + that leg = 0.358M CPU-s against 1.757M for the cold exact fit (−80 %), with the same
   minimum. The GN iterations beyond ~200 are wasted. (evidence: `logs/analyze_App.json`, `convergence_precond.png`)
4. GN is deterministic: G200 retraces G3 bitwise. A GN leg's endpoint at iteration N can therefore be reproduced
   with `--minimizerMaxiter N`. (evidence: `logs/fit_G200.log` vs `../261218-timed-fits/logs/fit_G3.log`)
5. Knowledge candidate (`rabbit_minimizer_tolerances.md`, the preconditioner section): "GN leg (~200 it) → warm
   exact trust-constr + full-scope spectral precondition, gtol 1e-6, is ~5× cheaper than a cold exact fit on the
   HQ s24 MPH card and converges to the same minimum; the indefinite start Hessian is handled by |Λ|".

---

## Open questions

- HARD-RULE re-timing (alone on 0-127) of G200 → A″ before it is quoted. The ratios are large enough that load
  differences cannot flip them, but the absolute CPU-s carry ±10-20 % condition noise.
- The best GN cap was not scanned (only 200 was tested). A″ suggests the exact leg's cost hardly depends on where in
  the GN plateau it starts, so 100-150 might save another ~0.03-0.05M CPU-s. Not tested.
- Whether a preconditioned exact leg straight from the cold start (no GN) is still slow on this card. The knowledge
  note says cold preconditioning is ~70× slower on CT18Z. Not tested here.
- `fitterAD.sh --gauss-newton` runs its second call as `--noFit`, so it would post-fit a non-minimum (G1-G3's crash).
  It needs to become a warm minimisation with the preconditioning flags. Code change, not done (out of scope).
