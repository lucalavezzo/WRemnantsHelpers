---
title: HARD-RULE re-time of the GN → preconditioned-exact recipe (GN caps 100/150/200, + exact-only X40)
slug: 261219-recipe-retime
study: ad-stack-benchmark
status: done          # active | done | paused | abandoned
created: 2026-12-19
updated: 2026-12-19
owner: study-worker
---

# HARD-RULE re-time of the GN → preconditioned-exact recipe

**Task:** Under the timing HARD RULE (alone on cores 0-127, THP off, membind 0, threads=128), what does
"Gauss-Newton capped at N iterations → warm exact trust-constr with full-scope spectral preconditioning" cost on MPH
for N = 100, 150, 200, and how does it compare with an exact-only path (exact trust-constr cold for ~40 iterations →
the same preconditioned exact leg), which separates Gauss-Newton's contribution from the preconditioner's? All runs
must reach E1's minimum (loss 367.1377217728).

---

## START HERE (status as of 2026-12-19 20:30)

- **Answer:** all four recipes converge to E1's minimum (|Δloss| ≤ 1e-10, max |Δx| ≤ 7.6e-6 σ, α_s ≤ 7e-7 σ). Under
  the HARD RULE, minimisation costs **R150 0.340M CPU-s / 2724 s** (best), R200 0.366M / 2926 s, R100 0.431M / 3450 s,
  and the exact-only X40 0.624M / 4932 s, against E1 1.757M / 13875 s and E0 6.355M / 13.87 h. Of E1 → R150
  (5.2× fewer CPU-s), the preconditioner alone (X40) gives 2.8×, and Gauss-Newton the other 1.8×. Cap: 150-200
  (flat); 100 is too early.
- **Next action:** none for this task. Orchestrator: choose the cap (150 or 200) and the `fitterAD.sh --gauss-newton`
  code change (second call = warm preconditioned minimisation); L8b.
- **Blocking on:** nothing.
- **Running:** nothing (queue slot 3879566 ended 20:07; all eight runs `Exit status: 0` in time_v).

---

## Log

### 2026-12-19
- 20:30 Analysis: `logs/analyze_{R100,R150,R200,X40}.json` (`scripts/analyze.sh`), `logs/minimize_cpu.txt`,
  `timing_table.md` (`scripts/table.py`), plot `loss_vs_time_recipes.png` (`scripts/plot_retime.py`).
- 20:07 **X40 done.** X40c: maxiter 40, +0.0785 (= E1's iterate 39 to all digits shown), 2437 s / 309k CPU-s, 312
  executed HVPs. X40x: gtol at 51 it, Δloss −1e-10, 6.0e-6σ; 2495 s / 315k CPU-s, 304 HVPs. Reference Hessian at
  X40c's end: λ in [0.0019, 1.42e4], κ 7.6e6, 0 negative. Siblings 0.0 % busy; rest of node 0 2.6 %, node 1 1.5 %.
- 18:42 **R200 done.** R200g = G200 bitwise (loss at it 199 identical to 16 digits). R200x reproduces A″ exactly:
  28 it, 233 executed HVPs / 45 LG replays, max |Δx| 7.045e-6σ (λ4), α_s −5.59e-7σ, all identical to App. HARD-RULE
  leg cost 230.5k CPU-s (App, unclean, 226.7k) and 1822 s (App 1792 s): the A″ number of 261219-gn-precond stands.
  R200g 1104 s / 135k CPU-s (G200 concurrent: 1092 s / 131k).
- 17:50 **R150 done.** R150g +0.160 (1.30σ, hq_mum_c; α_s −0.009σ), 854 s / 104k CPU-s; R150x gtol at 28 it,
  Δloss +7e-11, 7.6e-6σ; 1870 s / 235k CPU-s, 242 HVPs. Reference Hessian at R150g's end: λ in [0.099, 1.42e4],
  κ 1.4e5. R100g/R150g losses at iterations 99/149 equal G200's to 16 digits: GN is deterministic.
- 17:02 **R100 done.** R100g: maxiter 100 (Exit 0), loss +0.3675, max 2.09σ (hq_mum_c), α_s −0.23σ; 677 s wall
  (time -v, incl. setup), 76.6k user-s. R100x: gtol at 49 iterations (Exit 0), Δloss −1e-10, max |Δx| 3.0e-6σ,
  α_s 7e-7σ; 2911 s wall, 358k user-s, 358 executed HVPs / 84 LG replays. Its exact leg crawls (+0.0137 at it 23,
  +0.0035 at it 37, alternating rejected steps) where A″ from G200 converged in 28: starting further up the
  plateau costs more in the exact leg than the 100 GN iterations save. During R100 the siblings 384-511 were 1.7 %
  busy, node load ~125-139 = our 128 threads + ~10 (others). (evidence: `logs/analyze_R100.json`, `logs/status.txt`)
- 16:05 Mistake, fixed: an `ln -sfn` of mine replaced `logs/status.txt` by a self-referencing symlink for ~1 min; the
  four lines written before were restored by hand from the screen, no line was lost (the slot only appends at
  run start/end). `analyze.sh` is now pinned to node-1 cores 576-607 so the analysis never touches 0-127 while a
  timed run is live.
- 16:01 Queue launched, sequential, one slot only: cores 0-127 (`taskset`), `numactl --membind=0`, THP off
  (`261218-timed-fits/scripts/thp_off_exec.py`), `perf stat -I 10 s` (task-clock, cycles, instructions),
  `/usr/bin/time -v`, `threads=128`. Before each run the slot logs our own rabbit/SCETlib processes (only idle
  monitors), a 10 s busy measurement of 0-127 / their HT siblings 384-511 / rest of node 0 / node 1, and MemFree; after
  each run the run-averaged busy of the same groups (`scripts/cpubusy.py`, from `/proc/stat`). Node at launch: load 9.5,
  MemFree 415 / 327 GB, siblings 2.4 % busy.
- Run definitions (`scripts/runs.sh`; scripts copied from `261219-gn-precond`, unchanged apart from the paths and
  the HARD-RULE checks in `slot.sh`; minimisation only, `--noHessian --noEDM`; real card, blinded,
  `--constraints` (NPDomainConstraints) + lattice, `--freezeParameters lambda4_nu`; SCETlib `bench-scetlib-MPH`
  3f63f71f):
  - `R<N>g` = G3 cold (GN: overlay py4347, `bench-wrem-gn` de06f7cd / rabbit a8089e5,
    `--minimizerParamModelCurvature approximate`), `--minimizerMaxiter N`.
  - `R<N>x` = A″'s exact leg: py43, `bench-wrem` 12f56654 / rabbit cc42af6, warm (`--externalPostfit` the GN leg's
    endpoint snapshot = full parameter vector, `--minimizerWarmStart auto`), `--precondition --preconditionParams '.*'
    --preconditionBlocks none --preconditionTransform spectral`, gtol 1e-6, xtol 1e-10, barrierTol 1e-9, maxiter 600.
  - `X40c` = E1's settings (exact, MPH + py43) cold with `--minimizerMaxiter 40`; `X40x` = the same exact leg from it.
  - Iteration count for X40: E1's loss − minimum is +0.0898 at iteration 37 (first below 0.1), +0.0785 at 39 (= the
    40th iteration), +0.0887 at 40; i.e. 40 iterations put the cold exact fit at the same distance as G200's endpoint
    (+0.099). So 40 is kept as asked. (evidence: `../261218-timed-fits/logs/fit_E1.log`)

---

## Result

**What this is, and what it is not.**
- Minimisation only (`--noHessian --noEDM`, no post-fit), real data, α_s blinded, the L8 card / cache / model spec
  (HQ s24 MPH, `--constraints` NPDomainConstraints + LatticeCSTerm, `lambda4_nu` frozen, `threads=128`). The minimum is
  judged against E1's (loss 367.1377217728; σ = E1's post-fit σ), not by an EDM.
- **HARD RULE met for every run**: one run at a time, cores 0-127 (`taskset`), `numactl --membind=0`, THP off,
  `threads=128`; nothing else of ours running (only idle shells/monitors). Measured over each run (from `/proc/stat`):
  HT siblings 384-511 0.0-1.7 % busy, rest of NUMA node 0 1.6-3.1 %, node 1 1.3-1.6 %; MemFree node 0 ≥ 414 GB. The
  load average (~125-140) is our own 128 threads plus ~10. Conditions were uniform, so no repeat was needed.
- E1 and E0 are the 261218-timed-fits cold exact fits, also alone on 0-127. They are the reference, not reruns.
- "Leg" = from rabbit's "Perform iterative fit" to the last iteration: it **includes the preconditioner's reference
  Hessian** (~403 s / 50.5k CPU-s per exact leg) and **excludes setup** (card + cache load, ~66-73 s per process, so a
  two-process recipe pays ~140 s more wall than one process would). CPU-s, cycles and instructions come from
  `perf stat -I 10 s` over the leg window. Executed HVPs = SCETlib HVPs actually run (memo misses); the GN legs run none
  (their curvature products need no SCETlib call).
- Run names: `R<N>` = GN cold capped at N iterations (`R<N>g`), then the preconditioned exact leg (`R<N>x`: warm
  trust-constr from the GN endpoint's full vector, `--precondition --preconditionParams '.*' --preconditionBlocks
  none --preconditionTransform spectral`, gtol 1e-6, exactly A″ of `261219-gn-precond`). `X40` = E1's settings cold,
  capped at 40 iterations (`X40c`: E1 first goes below +0.1 at iteration 37 and is at +0.079 at 40, about where G200
  ends), then the same exact leg (`X40x`). Δloss = loss − 367.1377217728.

**Per leg** (full table with Gcycles / Ginstr / setup: [timing_table.md](timing_table.md)):

| run | leg | iterations | wall [s] | CPU-s | executed HVPs | peak RSS | end Δloss | max \|Δx\|/σ (param) | Δα_s/σ | exit, stop |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| R100 | GN cold | 100 | 611 | 74.1k | 0 | 62.7 GB | +0.368 | 2.1 (hq_mum_c) | −0.23 | 0, maxiter |
| R100 | exact precond | 49 | 2839 | 356.4k | 358 | 62.9 GB | −1e-10 | 3.0e-6 (λ2) | −7e-7 | 0, gtol |
| R150 | GN cold | 150 | 854 | 104.3k | 0 | 62.8 GB | +0.160 | 1.3 (hq_mum_c) | −0.009 | 0, maxiter |
| R150 | exact precond | 28 | 1870 | 235.5k | 242 | 62.5 GB | +7e-11 | 7.6e-6 (λ4) | +1e-7 | 0, gtol |
| R200 | GN cold | 200 | 1104 | 135.3k | 0 | 62.8 GB | +0.099 | 1.0 (λ4) | +0.010 | 0, maxiter |
| R200 | exact precond | 28 | 1822 | 230.5k | 233 | 62.3 GB | −3e-11 | 7.0e-6 (λ4) | −6e-7 | 0, gtol |
| X40 | exact cold | 40 | 2437 | 308.7k | 312 | 64.7 GB | +0.079 | 1.8 (λ2) | +0.020 | 0, maxiter |
| X40 | exact precond | 51 | 2495 | 315.3k | 304 | 62.6 GB | −1e-10 | 6.0e-6 (λ4) | +6e-7 | 0, gtol |

Takeaway: every recipe lands on E1's point; the exact leg's cost depends on where it starts, not on how close in loss.

**Per recipe (minimisation total = leg 1 + leg 2):**

| recipe | iterations | wall [s] | CPU-s | executed HVPs | reach Δloss ≤ 1e-4 at (wall / CPU-s) | wall / E1 | CPU-s / E1 |
|---|---:|---:|---:|---:|---|---:|---:|
| R100 | 100 + 49 | 3450 | 0.431M | 358 | 2929 s / 0.365M | 0.249 | 0.245 |
| **R150** | 150 + 28 | **2724** | **0.340M** | 242 | 2327 s / 0.290M | **0.196** | **0.193** |
| R200 | 200 + 28 | 2926 | 0.366M | 233 | 2426 s / 0.302M | 0.211 | 0.208 |
| X40 (no GN) | 40 + 51 | 4932 | 0.624M | 616 | 4393 s / 0.556M | 0.355 | 0.355 |
| E1 (MPH, exact cold) | 151 | 13875 | 1.757M | 1976 | 12300 s / 1.557M | 1 | 1 |
| E0 (F, exact cold) | 112 | 49932 (13.87 h) | 6.355M | 1902 | 42045 s / 5.359M | 3.60 | 3.62 |

Takeaway: R150 is 5.1× faster than E1 in wall (5.2× in CPU-s) and 18× faster than E0; R200 is within 8 % of it,
R100 costs 27 % more. Peak RSS is 62-65 GB for every leg (E1 66, E0 195).

![loss minus E1's minimum vs iteration, minimisation wall and CPU-s for R100/R150/R200/X40 with E1 and E0](loss_vs_time_recipes.png)

*Every curve here was taken alone on cores 0-127 under the HARD RULE, so the time axes are directly comparable.
Time starts at "Perform iterative fit" of the first leg; the second leg is appended (including its ~400 s reference
Hessian, the flat step), setups excluded. Log time axes.*

**Separating GN from the preconditioner.** E1 → X40 isolates the preconditioner (same exact minimiser, the first 40
cold iterations identical to E1's, then the preconditioned leg): 1.757M → 0.624M CPU-s, **2.8×**. X40 → R150 isolates
Gauss-Newton (same preconditioned leg, different first leg): 0.624M → 0.340M, **1.8×**. Two mechanisms make up GN's
share. A GN iteration costs ~0.7k CPU-s against ~7.7k for an exact cold iteration, since it runs no SCETlib HVPs.
And GN's endpoint is the better start: from R150/R200 the preconditioned leg needs 28 iterations, from X40c 51,
although X40c sits lower in loss (+0.079 against +0.160 / +0.099). X40c is 1.8σ off in λ2 and its reference Hessian is
worse conditioned (κ 7.6e6 against 1.4e5 at R150 and 1.5e6 at R200).

**The cap.** The total is flat between 150 and 200, since the extra 50 GN iterations (31k CPU-s) buy nothing in the
exact leg (28 iterations either way). At 100 the GN leg stops before it has crossed into the λ2/δλ2/λ4 valley (+0.37,
2.1σ in hq_mum_c, α_s −0.23σ). The reference Hessian built there (λ_min 0.08, κ 1.8e5) does not yet contain the
valley's soft direction (λ_min 0.009 at R200), so the exact leg first crawls (alternating rejected steps, 49
iterations, 358k CPU-s). There is a cliff below ~150 and a plateau above it, so 150 is the cheapest measured cap and
200 gives margin for a different card at +8 % cost.

**Reproducibility.** GN is deterministic: R100g/R150g/R200g reproduce G200's iterates to 16 digits. R200 reproduces
A″ of `261219-gn-precond` exactly (same 28 iterations, 233 HVPs, same endpoint to 1e-10σ). Its CPU-s under the HARD RULE
(0.366M) is within 2 % of the unclean A″ number (0.358M), which therefore stands.

**Physics read.** The answer is unchanged by the minimiser: every recipe ends at E1's point to ≤ 7.6e-6σ in any
parameter and ≤ 7e-7σ in α_s, with E1's constraint values (no active face). The cost of this fit is in a
strongly correlated, curved TMD valley (λ2/δλ2/λ4, κ ~1e6). Whitening with the exact Hessian removes most of the crawl
along it (the 2.8×). Gauss-Newton gets to the valley's entrance an order of magnitude more cheaply per iteration than
the exact minimiser and from a direction where the whitening transform is well conditioned (the 1.8×). GN cannot
finish alone (261218-timed-fits), the preconditioner from a cold start is not recommended (knowledge note), and the
hand-off has to happen after GN has entered the valley (≥ ~150 iterations here). α_s moves by at most 0.23σ at any
hand-off point and returns to E1's value, so no intermediate endpoint is usable as a result.

---

## Findings

1. Under the HARD RULE, GN 150 it → warm exact trust-constr with full-scope spectral preconditioning minimises the HQ
   s24 MPH card in 2724 s / 0.340M CPU-s against E1's 13875 s / 1.757M (5.1× wall, 5.2× CPU) and E0's 13.87 h /
   6.355M (18×), and lands on the same minimum. (evidence: `timing_table.md`, `logs/analyze_R150.json`)
2. Decomposition: preconditioner alone (exact cold 40 it → precond leg) 2.8× vs E1; GN on top 1.8× more. GN pays both
   by cheap iterations (no SCETlib HVPs) and by a better-conditioned hand-off point (28 vs 51 exact iterations).
   (evidence: `logs/analyze_X40.json`, `logs/minimize_cpu.txt`)
3. The GN cap has a cliff below ~150 (R100 +27 %: reference Hessian taken before the valley is reached, λ_min 0.08) and
   a plateau 150-200 (+8 % at 200). (evidence: `logs/fit_R100x.log` preconditioner line and trajectory)
4. GN legs and the preconditioned exact leg are deterministic run to run (R200 ≡ G200 → A″ to all digits), so a
   capped GN leg is exactly the first N iterations of the uncapped one, and the A″ CPU-s (0.358M, unclean) agree with
   the HARD-RULE number to 2 %. (evidence: `logs/fit_R200g.log` vs `../261219-gn-precond/logs/fit_G200.log`)
5. Knowledge candidate (`rabbit_minimizer_tolerances.md`, preconditioner section): "GN cold ~150-200 it → warm exact
   trust-constr + full-scope spectral precondition (gtol 1e-6): ~5× cheaper than a cold exact fit on the HQ s24 MPH
   card; hand off only after GN has entered the TMD valley (an earlier hand-off builds the whitening on the wrong
   curvature and the exact leg crawls)".

---

## Open questions

- Whether the 150 cap transfers to other cards (CT18Z nominal, walled setups): the cliff position is set by when GN
  enters the TMD valley, which is card-dependent. A cap by GN progress (e.g. hand off once the GN step/loss decrease
  stalls) might be more robust than a fixed N. Not tested.
- The two-process recipe pays setup twice (~70 s each); a single-process implementation in `fitterAD.sh` would save
  it (code change, out of scope).
- The ~400 s reference Hessian is now ~20 % of the exact leg's wall; a cheaper reference (e.g. GN curvature) was not
  tried.
