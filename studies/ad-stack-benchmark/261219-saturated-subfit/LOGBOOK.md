---
title: L8b projected ptll saturated sub-fit, baseline (F) vs full stack (MPH + !43)
slug: 261219-saturated-subfit
study: ad-stack-benchmark
status: done          # active | done | paused | abandoned
created: 2026-12-19
updated: 2026-12-20
owner: study-worker
---

# L8b projected ptll saturated sub-fit: F vs MPH + !43

**Task:** What does fitterAD's projected-ptll saturated step (warm from the main fit, full-scope spectral
preconditioning) cost on the baseline build F (S0, warm from E0) and on the full exact stack MPH + !43 (S1, warm from
E1), per phase in wall and CPU-s, and do the two give the same saturated result (2ΔNLL, ndf, p-value)?

---

## START HERE (status as of 2026-12-20 07:45)

- **Answer:** the saturated step costs 4.29M CPU-s / 9.35 h / 198 GB on F (S0) and 0.853M CPU-s / 1.88 h / 66 GB on
  MPH + !43 (S1): 5.0× less CPU, 3.0× less memory. Both give the same result: projected ptll saturated 2ΔNLL = 72.103,
  ndf 39, p = 0.099 %; sub-fit losses agree to 2.5e-11 and end points to 1.1e-3 σ.
- **Next action:** none. Task closed.
- **Blocking on:** nothing.
- **Running:** nothing. The queue (PID 3909343) ended 2026-12-20 07:23; both exits are `Exit status: 0` in `time_v.txt`.

---

## Setup

- **Command:** exactly fitterAD's saturated step, invoked through fitterAD's own `--saturated-from` (skips the main
  fit, runs only the saturated call): `fitterAD.sh <card> -c <cache> -o <out> -p S<n> --constraints --lattice
  --saturated-from <E0|E1 fitresults> -f "threads=128 signal_proc=Z -v 4 --freezeParameters lambda4_nu"` →
  `rabbit_fit.py <card> --jitCompile off -t 0 --postfix S<n>_sat --precondition --preconditionParams .*
  --preconditionBlocks none --preconditionTransform spectral -m Project ch0 ptll --computeSaturatedProjectionTests
  --computeHistErrors --saveHists <lattice τ=8> <NPDomainConstraints, trust-constr tolerances> --minimizerWarmStart auto
  --minimizerGtol 1e-5 --snapshotFile ... <param model> <-f tokens> --externalPostfit <main> --noFit`.
  `workflows/fitterAD.sh` is the same working-tree file (mtime 12-13) that E0/E1 ran.
- Card, cache, model spec, lattice (XRootD-first shim), softplus constraints: identical to E0/E1
  (`../261218-timed-fits/LOGBOOK.md` Setup). Blinded.
- **S1** = `bench-scetlib-MPH` + overlay `py43`, warm from `261218_timed_fits/E1/fitresults_E1.hdf5`.
  **S0** = `bench-scetlib-F`, no overlay, warm from `261218_timed_fits/E0/fitresults_E0.hdf5`. Both on `bench-wrem`
  (rabbit cc42af6, which has the warm start #195 and constrained preconditioning #194).
- **Timing (HARD RULE):** one run at a time, `taskset -c 0-127`, THP off, `numactl --membind=0`, `perf stat -I 10 s`,
  `/usr/bin/time -v` (exit code = `Exit status` in `time_v.txt`, never perf's rc), SCETlib call counters (shim),
  10 s RSS/CPU sampler, `/proc/stat` busy of 0-127 / HT siblings 384-511 / rest of node 0 / node 1 before and over the
  run. Gate: recipe-retime queue ended, no `rabbit_fit.py` of ours, node-0 free+inactive ≥ 100 GB (S1) / 230 GB (S0).
- Scripts: `scripts/queue.sh`, `scripts/fit_incontainer.sh` (env = `261218-timed-fits/scripts/fit_incontainer.sh`),
  `scripts/cpubusy.py` (copied from recipe-retime).

---

## Log

### 2026-12-20
- 07:23 **S0 ended, `Exit status: 0`**. 9:20:45 wall, user+sys 4.255M CPU-s, max RSS 198.3 GB; run-average busy 0-127
  99.5 %, HT siblings 0.0 %; load 108 → 118 (other users, other cores). Sub-fit status 1 (gtol), 66 it, nfev 82,
  njev 50, nhev 50, CG 670, optimality 2.5e-6, final loss 331.0862801293; EDM 2.7e-9. Preconditioner reference
  Hessian took 1810.9 s (no !43 memo, recomputed). Saturated printout identical to S1 (72.1 / 39 / 0.1 %).
- 07:40 analysis: `scripts/analyze_sat.py --runs S1 S0 --json timing.json` → `timing_table.md`;
  `scripts/compare_sat.py S1 S0` → `compare_S0_S1.txt`; `scripts/plot_sat.py` → `subfit_loss_vs_time.png`.
  The S0 and S1 loss trajectories agree to ≤ 3e-5 through iteration 10, differ by 1e-3 by iteration 20 and separate
  from iteration ~40 (+0.29 at 45): round-off path divergence, as E0 vs E1 (151 vs 112 it).

### 2026-12-19
- 22:02 **S1 ended, `Exit status: 0`** (time_v). 1:53:01 wall, user+sys 847.8k CPU-s, max RSS 65.8 GB; run-average busy
  0-127 98.2 %, HT siblings 0.1 %. Sub-fit: trust-constr status 1 (gtol), 80 it, nfev 100, njev 60, nhev 60, CG 715,
  optimality 9.6e-6, barrier 1e-9 throughout; final loss 331.08628015 (start 367.13772177). EDM at the sub-fit
  minimum 2.6e-8. Projected ptll saturated: 2ΔNLL 72.1, ndf 39, p 0.1 %. Analysis scripts written and tested on S1:
  `scripts/analyze_sat.py` (phases from log markers × perf/counts/sampler → `timing_S1.json`), `scripts/compare_sat.py`,
  `scripts/plot_sat.py`. S0 started right after (node-0 free+inactive 661 GB, pre-start busy 1.2 % / 0.0 %).
- 20:08 S1 started (recipe-retime ended 20:07: "no pending runs, slot ends"). Node-0 free+inactive 661 GB, load
  43 → falling; 10 s pre-start busy: 0-127 0.2 %, HT siblings 1.3 %. Log: model built, the loaded E1 point
  reproduces E1's in-fit numbers (full saturated 2ΔNLL 734.28 / ndf 775 / p 84.99 %, ptll linear χ² 68.35/39);
  ~400 s for a dense Hessian before the sub-fit (hist errors); preconditioner reference Hessian 3.6 s (!43 memo hit);
  spectral whitening of 3771 parameters, κ 1.9e6, 2 negative eigenvalues; warm start loss = 367.1377217728 (= E1's
  minimum), barrier from 1e-9; iterating ~15-50 s per iteration.
- 16:18 queue launched (PID 3909343), waiting for recipe-retime (at R100x of 8 runs at 16:13).

---

## Result

**What kind of evidence this is.**
- Two real-data runs of fitterAD's saturated step on the L5 card + merged `hq_btqt_s24_261215` cache, blinded, via
  fitterAD's own `--saturated-from` (identical command, see Setup). They differ only in the SCETlib build and the start:
  S1 = MPH + !43 (E1's stack) loads E1's fit result; S0 = F (baseline) loads E0's. E0 and E1 are the same minimum to
  4e-11 in loss and 8e-7 σ (`../261218-timed-fits`), so the starts are equivalent.
- HARD RULE conditions: one run at a time on cores 0-127 (run-average busy 98-99.5 %, HT siblings 384-511 ≤ 0.1 %),
  THP off, membind 0, `threads=128`, OpenBLAS 64 (as E0/E1). Other users kept the node load at ~110-135 on other
  cores. Each run once, so there is no scatter estimate; `261217-percall-timings` found ±10-16 % CPU-s drift for
  identical work. The ratios below (≈ 5×) are far outside that.
- The two sub-fits take different trust-constr paths: they agree to ≤ 3e-5 in loss through iteration 10 and separate
  after ~40 (round-off, as E0 vs E1). So the sub-fit ratio mixes per-call speed with path length (66 vs 80 iterations);
  per-HVP numbers are given to separate them.
- Not tested: GN on the sub-fit (Decision 12-19: not now); cold or unpreconditioned sub-fits; toys.

### 1. Cost per phase

Phases are cut at log markers (`scripts/analyze_sat.py` docstring): **setup** = container start → model built;
**pre-subfit** = full saturated test at the loaded point + ptll hists with errors (one dense Hessian, 56 HVPs);
**precond** = the spectral preconditioner's reference Hessian + whitening; **sub-fit** = the projected-saturated
minimisation (39 extra per-bin ptll parameters, 3771 floating); **post-subfit** = EDM at the sub-fit minimum (one
dense Hessian) + χ² printout. CPU-s and Ginstr = perf task-clock / instructions:u summed in each window. LG = SCETlib
value+Jacobian replays at a new point (hits in brackets); HVP req / exec = requested by rabbit / actually run by
SCETlib (the difference is !43's memo).

| run | phase | wall | CPU-s | Ginstr | peak RSS GB | LG (hits) | HVP req / exec |
|---|---|---:|---:|---:|---:|---:|---:|
| **S1** (MPH + !43) | setup | 57 s | 2.9k | 17k | 54 | 4 (1) | 0 / 0 |
| | pre-subfit | 7.1 min | 53k | 254k | 60 | 7 (3905) | 57 / 56 |
| | precond | 10 s | 0.7k | 2.4k | 62 | 0 | 57 / **0** |
| | **sub-fit** | **1.64 h** | **747k** | 3.51M | 66 | 119 | 899 / 769 |
| | post-subfit | 6.5 min | 50k | 238k | 66 | 0 | 57 / 56 |
| | **total** | **1.88 h** | **853k** | 4.03M | **66** | 130 | 1070 / 881 |
| **S0** (F) | setup | 2.4 min | 13.9k | 98k | 188 | 4 (1) | 0 / 0 |
| | pre-subfit | 27.9 min | 213k | 1.13M | 193 | 4 | 57 / 56 |
| | precond | 30.3 min | 232k | 1.04M | 195 | 0 | 57 / 56 |
| | **sub-fit** | **7.83 h** | **3.59M** | 16.2M | 198 | 97 | 823 / 823 |
| | post-subfit | 30.3 min | 232k | 1.03M | 198 | 0 | 57 / 56 |
| | **total** | **9.35 h** | **4.29M** | 19.5M | **198** | 105 | 994 / 991 |

`/usr/bin/time -v` agrees with perf: S1 847.8k user+sys, 1:53:01, 65.8 GB; S0 4.255M, 9:20:45, 198.3 GB. Full table:
[timing_table.md](timing_table.md); per-phase JSON incl. every iteration: `timing.json`.

Sub-fit minimiser (scipy trust-constr, warm, barrier 1e-9 from the start, gtol 1e-5):

| run | status | nit | nfev / njev / nhev | CG iterations | optimality | EDM at the end |
|---|---|---:|---|---:|---:|---:|
| S1 | 1 (gtol) | 80 | 100 / 60 / 60 | 715 | 9.6e-6 | 2.6e-8 |
| S0 | 1 (gtol) | 66 | 82 / 50 / 50 | 670 | 2.5e-6 | 2.7e-9 |

Takeaways:
- **Whole saturated step: S0/S1 = 5.0× in CPU-s (4.29M vs 0.853M), 5.0× in wall, 3.0× in peak RSS (198 vs 66 GB).**
- **Sub-fit: 4.8× in CPU-s** although S1 ran 14 more iterations. Per executed HVP (sub-fit CPU-s / HVPs executed,
  LG cost included) S0 pays 4.37k and S1 0.97k CPU-s: 4.5×, the !46 + !50 per-call factor seen in E0/E1. !43's memo
  served 130 of S1's 899 requested sub-fit HVPs (14 %).
- **The dense Hessians around the sub-fit:** S0 runs three (hist errors, preconditioner reference, EDM; 676k CPU-s,
  88 min, 16 % of the step). S1 runs two at ~7 min each; its preconditioner reference is served entirely from the !43
  memo (the hist-error Hessian at the same point; 10 s instead of 30 min).
- **Relative to the main fit:** the saturated step adds 47 % of E1's CPU-s on the stack (0.853M on 1.81M) and 61 % of
  E0's on F (4.29M on 7.06M). A full `fitterAD.sh --constraints --lattice --computeSaturatedProjectionTests` fit is
  therefore 2.66M CPU-s (~5.9 h) on MPH + !43 vs 11.35M (~24.8 h) on F: 4.3×.
- Per-call costs × call counts under-predict the sub-fit here (S0 2.8M predicted vs 3.59M; S1 0.68M vs 0.75M), unlike
  E0/E1's minimisations (≤ 5 %). Even S0's dense Hessians cost 3.8-4.1k CPU-s per HVP against the 3.2k micro-benchmark,
  so part of the gap is the larger (3771-parameter, Composite) model's rabbit-side overhead per call. Not chased.

![Projected-saturated sub-fit, loss minus each run's own final loss vs iteration, wall and CPU-s, S1 vs S0](subfit_loss_vs_time.png)

*Caveat for the figure: single runs, each alone on cores 0-127; time origin = the sub-fit's first loss evaluation
(the preconditioner is excluded, it is its own row above). The two curves are on the same y-axis only because their
final losses agree to 2.5e-11.* Takeaway: the paths coincide for ~40 iterations and then split by round-off; S0
reaches gtol in fewer iterations, but every one costs ~5.8× more (54k vs 9.3k CPU-s per iteration).

### 2. Saturated result: S0 vs S1 (and vs E0/E1's in-fit numbers)

How to read this: 2ΔNLL of the projected test = 2 × (main-fit loss − sub-fit loss); rabbit prints it to 3 digits, so
the precise value is formed from the two losses (start loss of the sub-fit = the loaded main minimum). p from χ²(ndf).
Position differences use E0's post-fit σ for the 3732 parameters the main fit has; the 39 per-bin ptll saturation
parameters exist only in the sub-fit and are compared raw. Only differences are printed (blinded).

| quantity | S1 (MPH + !43, from E1) | S0 (F, from E0) | difference |
|---|---:|---:|---:|
| **projected ptll saturated 2ΔNLL** | 72.10288324 | 72.10288329 | 5e-8 |
| ndf | 39 | 39 | – |
| p-value | 0.0988 % | 0.0988 % | – |
| sub-fit final loss | 331.0862801528 | 331.0862801293 | 2.4e-8 |
| end point, max \|Δx\|/σ (3732 shared params) | – | – | 1.1e-3 (hq_mum_c); α_s 2.1e-4 σ |
| end point, 39 per-bin params, max \|Δx\| | – | – | 2.4e-6 |
| full saturated test at the loaded point | 734.28 / 775, p 84.99 % | 734.28 / 775, p 84.99 % | identical (= E0/E1's in-fit printout) |
| ptll linear χ² at the loaded point | 68.35 / 39, p 0.25 % | 68.35 / 39, p 0.25 % | identical (= E0/E1) |

Full printout: [compare_S0_S1.txt](compare_S0_S1.txt).

Takeaways:
- **S0 and S1 give the same projected saturated test** (2ΔNLL 72.103 / 39, p = 0.099 %), the 2.4e-8 loss difference
  being both sub-fits' gtol 1e-5 tails. The end points agree to 1.1e-3 σ; the largest gap is in hq_mum_c, the
  parameter the sub-fit moves most (+10.8 σ from the main minimum), i.e. along the flattest direction. The stack is
  validated for the saturated step too.
- E0/E1 printed only the FULL saturated test (734.28 / 775) and the ptll linear χ² (68.35 / 39); both reappear
  identically here. The projected value (72.10 / 39) is new: it is a likelihood-ratio refit, not the linear χ² with
  the post-fit covariance, so the two need not agree (they are within 4 here).
- In the sub-fit the main-fit parameters move a lot in main-fit σ units (hq_mum_c +10.8, hq_mum_b +5.4,
  resumTNP_b_qqV +3.7, α_s −3.5, λ2_ν +2.3): the 39 per-bin ptll scales absorb the ptll shape, and α_s/HQ/TNP
  directions that were fixed by it become loose. That is what the projected test measures; identical in S0 and S1.

### Physics read
- For the benchmark: the exact stack (MPH + !43) reproduces the baseline's saturated step to round-off and makes it 5×
  cheaper in CPU and 3× lighter in memory, as in the main fit. The saturated step is a large part of a full nominal fit
  (≈ half the main fit's CPU), so the stack's gain carries over to the full `fitterAD` recipe (4.3× overall).
- For the analysis: on this massive-HQ (Stage-24-like) card the ptll projection FAILS (p = 0.1 %), while the full
  saturated test passes (p = 85 %). This is the same pattern as the CT18Z nominal fits
  (`knowledge/20_frameworks/saturated_gof_tests.md` §6: projection fails, full test passes, attributed there to a
  normalisation-vs-shape tension plus a smooth y-independent ptll wave). This task did not diagnose it on this card;
  it only shows that the failure does not come from the build. The sub-fit's large α_s shift (−3.5 σ when the ptll
  shape is freed) is the same α_s-vs-ptll-shape coupling noted there.

---

## Findings

1. MPH + !43 reproduces F's projected ptll saturated step to round-off: 2ΔNLL 72.10288324 vs 72.10288329 (ndf 39,
   p 0.099 %), end points within 1.1e-3 σ — (evidence: `compare_S0_S1.txt`, both logs).
2. Saturated step cost: F 4.29M CPU-s / 9.35 h / 198 GB vs MPH + !43 0.853M / 1.88 h / 66 GB (5.0× CPU, 3.0× RSS);
   sub-fit 3.59M (66 it, 823 HVPs) vs 0.747M (80 it, 769 of 899 HVPs) — (evidence: `timing_table.md`, `time_v.txt`).
3. With !43 the preconditioner's reference Hessian is free (served by the memo from the hist-error Hessian at the same
   point, 10 s); without it F recomputes it (30 min, 232k CPU-s) — (evidence: logs, "Preconditioner reference matrix
   (hessian) took 3.6 s / 1810.9 s").
4. The saturated step is ≈ 0.5-0.6× the main fit's CPU; a full fitterAD fit with the saturated test: 2.66M (stack) vs
   11.35M (F) CPU-s — (evidence: this table + `../261218-timed-fits/timing_table.md`).
5. On this card the ptll projected saturated test fails (p 0.1 %) while the full test passes (p 85 %), the CT18Z
   pattern of `knowledge/20_frameworks/saturated_gof_tests.md` §6 — (evidence: logs).

---

## Open questions

- Per-call × count under-predicts the sub-fit by 10-29 % (S1 / S0), unlike the main fits (≤ 5 %); probably rabbit-side
  per-call overhead of the larger Composite model (3771 params). Not chased.
- The ptll projection failure on this card (p 0.1 %) is not diagnosed here; whether it is the CT18Z §6 mechanism
  (normalisation-vs-shape) would need the §6 forensics on this card.
- GN for the sub-fit was not tested (Decision 12-19). The recipe-retime result (GN → precond exact) does not transfer
  automatically: the sub-fit is already warm and preconditioned.
