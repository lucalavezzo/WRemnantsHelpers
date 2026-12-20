---
title: L8 timed cold fits (G1, G2, G3, E1, E0)
slug: 261218-timed-fits
study: ad-stack-benchmark
status: done          # active | done | paused | abandoned
created: 2026-12-18
updated: 2026-12-19
owner: study-worker
---

# L8 timed cold fits (G1, G2, G3, E1, E0)

**Task:** On the real card and the merged `hq_btqt_s24_261215` cache, what does each benchmark variant cost per fit
phase (minimisation, post-fit Hessian/covariance, impacts: wall, CPU-s, cycles/instructions, peak RSS, iteration and
HVP counts) in a cold `fitterAD.sh --constraints --lattice` fit, and does each reach E0's minimum?

---

## START HERE (status as of 2026-12-19 12:10)

- **Answer:** E1 (MPH + !43) reaches E0's minimum exactly: Δloss 4e-11, max |dx|/σ 8e-7, covariance and impacts within
  2e-6. It costs 3.9× less CPU-s (1.81M vs 7.06M), takes 3.98 h instead of 15.4 h of wall, and peaks at 67 GB RSS
  instead of 197 GB. The GN fits G1-G3 did NOT converge: maxiter 600 with the barrier stuck at 0.004, ending
  +0.053-0.058 in loss and 1.1-1.2σ (in λ2/δλ2) from E0, with α_s within 0.014σ. All three then crashed in the
  post-fit (Hessian not PD, no active face), so they have no covariance or impacts.
- **Next action:** none. Task closed. GN convergence is handled in `261219-gn-convergence`.
- **Blocking on:** nothing.
- **Running:** nothing. The queue ended 2026-12-19 11:50.

---

## Setup (how the fits are run)

- **Command**: `workflows/fitterAD.sh <card> -c <cache> -o <out>/<V> -p <V> --constraints --lattice -f "threads=128
  signal_proc=Z -v 4 --freezeParameters lambda4_nu [--minimizerParamModelCurvature approximate]"`. Without
  `--computeSaturatedProjectionTests` fitterAD makes ONE rabbit call: cold trust-constr minimisation (NPDomainConstraints
  softplus, LatticeCSTerm τ = 8) + post-fit dense Hessian / face-held covariance + traditional and global impacts +
  `-m Project ch0 ptll` hists with errors. No saturated sub-fit (L8b, separate). Blinded (no `--unblind`).
  Cold start = the card/anchor default, identical for all five.
- Card `/ceph/.../261217_Z_2D_card_hqs24/ZMassDilepton_ptll_yll_adexclpdf/ZMassDilepton.hdf5`; cache
  `/ceph/.../261217_chain_run/fitlink/cache.{npz,conf}` → merged `hq_btqt_s24_261215`.
- **Variants** (`scripts/variants.sh`, per `261216-bench-builds` §1): G1 = F + py4347, G2 = M + py4347, G3 = MPH +
  py4347 (all on `bench-wrem-gn` = rabbit #244/#251/#250 + WRemnants #806, with `--minimizerParamModelCurvature
  approximate`); E1 = MPH + py43, E0 = F (both on `bench-wrem`, rabbit main cc42af60). Only difference between the
  commands: the paths and, for G, the curvature flag.
- **Timing conditions** (HARD RULE, `261217-percall-timings` recipe): one fit at a time, `taskset -c 0-127` (NUMA node 0,
  physical cores), THP off (`prctl(PR_SET_THP_DISABLE)`, `scripts/thp_off_exec.py`), `numactl --membind=0`,
  `threads=128` in the model spec, OpenBLAS capped at 128. Gate before each start (`queue.sh`): node-0 MemFree +
  Inactive(file) ≥ 230 GB (F builds) / 100 GB (M, MPH), no other heavy process of ours, user threads < 20000.
- **What is recorded** per fit, in `<out>/<V>/`:
  - `fit_<V>_<ts>.log`: the full log, every line prefixed with its epoch time (`scripts/ts.py`), incl. rabbit's
    `[timing]` lines (`fitter.minimize()`, `loss_val_grad_hess() (postfit cov)`, `edmval_cov()`, `impacts_parms()`,
    `global_impacts_parms()`, `save_hists()`), load average at start/end, versions, `nproc`, affinity;
  - `perf_interval.csv`: `perf stat -I 10000` task-clock (CPU-ms), cycles:u, instructions:u per 10 s, so each phase's
    CPU-s / cycles / instructions = sum over its time window (start epoch in the log);
  - `time_v.txt`: `/usr/bin/time -v` totals (wall, user+sys, max RSS);
  - `sampler.txt`: every 10 s, cumulative CPU-s, RSS, HWM, threads, node-0 free, loadavg (cross-check);
  - `counts.txt`: one timestamped line per SCETlib call from an instrumentation shim (`scripts/shim/sitecustomize.py`,
    no repo change, numbers unchanged, same counting rules as the per-call harness): `lg_replay`/`lg_hit`
    (values_and_jacobian at a new / cached point), `hvp_req`/`hvp_req0` (`_hvp_memo`, non-zero/zero direction),
    `hvp_exec` (a real SCETlib HVP sweep).

### Expected timeline (per-call costs of `261217-percall-timings` × assumed call counts; a guess, not a measurement)

Setup (cache load + trace) ~3-4 min each. Assumed ~60-100 trust-constr iterations, ~5-10 CG HVPs per exact iteration;
post-fit = 1 dense Hessian (56 HVPs) with the !43 memo, up to 3 without it (E0).

| fit | minimisation | post-fit | total (rough) |
|---|---|---|---|
| G1 (F + GN) | 60-100 × 12.5 s ≈ 15-25 min | 1 Hessian 24 min | ~45-60 min |
| G2 (M + GN) | ≈ G1 | 24 min | ~45-60 min |
| G3 (MPH + GN) | 60-100 × 3.5 s ≈ 4-6 min | 6 min | ~15-20 min |
| E1 (MPH + !43) | 60-100 × (3.5 + 5-10 × 6.4 s) ≈ 0.6-2 h | 6 min | ~1-2 h |
| E0 (F) | 60-100 × (12.5 + 5-10 × 25 s) ≈ 2.5-7 h | up to 3 × 24 min | ~4-8 h |

Total ≈ 7-12 h. GN fits may need more iterations than exact ones (that is part of what L8 measures).

---

## Log

### 2026-12-19
- 11:50 E0 ended, exit 0, and the queue is done. Ran `scripts/analyze_timing.py --json timing.json` (→ `timing_table.md`)
  and `scripts/compare_minima.py --ref E0` (→ `compare_vs_E0.txt`). E0's minimisation actually ended at iteration 112;
  iteration 107 was not its last.
- 09:35 resumed for the analysis. G1, G2, G3, E1 ended; E0 still running.
  - **The queue's `rc=0` for G1-G3 is wrong.** `perf stat -I` returns 0 whatever its child returns, so the exit code is
    lost; `/usr/bin/time` records `Exit status: 1` for all three GN fits. And "result present" only means rabbit opened
    the file at start (`fitresults_G*.hdf5` hold `meta` only).
  - **G1-G3 crashed in the post-fit**, after the dense Hessian:
    `ValueError: face_held_covariance: no constraint is active and the loss Hessian is not positive definite on the
    floating parameters: this is not a minimum.` So there is no covariance, no impacts and no hists for the GN fits.
    Their end points are their converged snapshots (`snapshot_fitresults_G*.hdf5`, written "(converged)" at maxiter).
    This fits the orchestrator's diagnosis: trust-constr hit maxiter 600 with the barrier stuck at 0.004, so the end
    point sits inside the barrier, off the minimum.
  - E0 at 09:35 was still MINIMISING, not in its post-fit: iteration 107 at 08:02 (loss 367.13772179579, optimality
    3.0e-5, barrier 6.4e-6), with HVPs executing since then and no `[timing] fitter.minimize()` line yet. Its post-fit
    on F without !43 re-executes the dense Hessian for impacts and hists. Waiting on the `E0: END` line (watcher in
    this session).
  - Analysis scripts: `scripts/analyze_timing.py` (per-phase table from log windows × perf / counts / sampler) and
    `scripts/compare_minima.py` (snapshot differences in units of the reference σ; σ ratios, covariance, impacts when
    both fits have results). Tested with E1 as the reference.

### 2026-12-18
- 08:44 queue launched (PID 726622); G1 started (node-0 avail 650 GB, load 129).
- 08:52 G1 confirmed clean: model built ("fitting 57 of 65 SCETlib parameter(s) + 2 envelope nuisance(s) = 59 total"),
  LatticeCSTerm armed (same "lattice-only refit not converged" warning as the L5 model test), trust-constr iterating
  (~14 s per loss+grad, loss 1630.30 at iteration 2), RSS 189 GB, perf intervals and SCETlib counters being written
  (GN minimisation: 10 `lg_replay`, 0 `hvp_req`, as expected with the second-order switch off). Load average now ~245
  (other users).
- Recording quirks (not problems): `[bench] nproc=1` is GNU `nproc` honouring `OMP_NUM_THREADS=1` (narf's setup); the
  affinity line (0-127) is the real core set. OpenBLAS = 64 (narf's min(nproc, 64), same as the per-call harness).
  `counts.txt` has two `patched` lines: the version-print `python3 -c` imports scetlib_tf too. rabbit creates
  `fitresults_<V>.hdf5` at start, so the queue's "skip if result exists" check only works for a COMPLETED fit; delete a
  crashed fit's directory (after its process is gone) before re-queuing it.
- Before: smoke test of the environment in v69 (overlay import path, shim patches `ScetlibCachedXsecTF`,
  `rabbit_fit.py --help` has `--minimizerParamModelCurvature` in bench-wrem-gn, THP-off wrapper reports
  PR_GET_THP_DISABLE = 1, numactl + perf usable) — (evidence: this Log; scripts in `scripts/`).
- Node at start: submit82, load ~137, node 0 MemFree 36 GB + 645 GB inactive page cache, swap 134/139 GB used (other
  users), no heavy process of ours.

---

## Result

**What kind of evidence this is.**
- Five real-data cold fits on the L5 card + merged `hq_btqt_s24_261215` cache, blinded, with the same start and the
  same command. The only differences are the variant paths and, for G, `--minimizerParamModelCurvature approximate`
  (see Setup).
- One fit at a time on cores 0-127, THP off, memory bound to node 0, `threads=128`.
- Shared node: the load average from other users was 100-200 for G1-E1 and rose to ~400 during E0's last hours. So
  wall time is indicative; CPU-s and instructions (perf, user space) are the comparison metrics.
- Each fit ran once, so this is no scatter estimate: `261217-percall-timings` found ±10-16 % CPU-s drift for identical
  work.
- **Saturated sub-fit not included** (L8b).
- GN rows: their numbers cover a minimisation that hit maxiter, plus a post-fit Hessian before a crash. They are NOT
  the cost of a converged GN fit.

### 1. Cost per phase

How to read the table:
- **Phases** come from rabbit's own `[timing]` windows. setup = container start → minimisation start (imports, card
  and cache load, model build, trace). The post-fit Hessian is the dense `loss_val_grad_hess`. Impacts = traditional +
  global. hists = `save_hists` with errors (ptll projection), which includes a dense Hessian when !43 is absent.
- **CPU-s, Gcycles, Ginstr** are perf task-clock, cycles:u and instructions:u summed over each window.
- **LG** = SCETlib value+Jacobian replays at a new point.
- **HVP req / exec** = HVPs rabbit asked for / SCETlib sweeps actually run.

| fit | phase | wall | CPU-s | Ginstr | peak RSS GB | LG | HVP req / exec | iterations (nit / nfev / njev / CG) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **E0** (F) | setup | 2.6 min | 14.7k | 105k | 189 | 5 | – | |
| | minimisation | **13.87 h** | **6.36M** | 36.8M | 195 | 129 | 1902 / 1902 | 112 / 104 / 78 / 1748, status 1 |
| | post-fit Hessian | 29.6 min | 226k | 1.03M | 196 | 0 | 57 / 56 | |
| | impacts (trad + global) | 28.3 min | 215k | 1.03M | 197 | 0 | 57 / 56 | |
| | hists | 32.1 min | 245k | 1.03M | 196 | 0 | 57 / 56 | |
| | **total** | **15.41 h** | **7.06M** | 40.0M | **197** | 134 | 2073 / 2070 | |
| **E1** (MPH + !43) | setup | 64 s | 3.1k | 19k | 54 | 5 | – | |
| | minimisation | **3.85 h** | **1.76M** | 8.87M | 66 | 179 | 2701 / 1976 | 151 / 142 / 104 / 2494, status 1 |
| | post-fit Hessian | 6.2 min | 47k | 240k | 67 | 0 | 57 / 56 | |
| | impacts (trad + global) | 5.7 s | 0.4k | 1.8k | 67 | 0 | 57 / 0 | |
| | hists | 15 s | 1.1k | 3.9k | 67 | 3 | 57 / 0 | |
| | **total** | **3.98 h** | **1.81M** | 9.14M | **67** | 187 | 2872 / 2032 | |
| **G1** (F + GN) | setup | 3.2 min | 15.0k | 106k | 189 | 5 | – | |
| | minimisation | 2.59 h | 1.17M | 6.67M | 192 | 717 | 0 / 0 | 600 / 597 / 475 / 4481, **status 0 (maxiter)** |
| | post-fit Hessian | 23.9 min | 183k | 1.03M | 194 | 0 | 57 / 56 | then crash |
| | total | 3.05 h | 1.37M | 7.82M | 194 | 723 | 57 / 56 | |
| **G2** (M + GN) | setup | 2.2 min | 7.7k | 51k | 55 | 5 | – | |
| | minimisation | 3.21 h | 1.44M | 5.89M | 63 | 717 | 0 / 0 | 600 / 597 / 475 / 4481, status 0 |
| | post-fit Hessian | 27.5 min | 200k | 1.03M | 65 | 0 | 57 / 56 | then crash |
| | total | 3.71 h | 1.65M | 6.98M | 65 | 723 | 57 / 56 | |
| **G3** (MPH + GN) | setup | 67 s | 3.2k | 18k | 54 | 5 | – | |
| | minimisation | 48.2 min | 344k | 1.17M | 62 | 696 | 0 / 0 | 600 / 597 / 496 / 4442, status 0 |
| | post-fit Hessian | 6.5 min | 49k | 240k | 65 | 0 | 57 / 56 | then crash |
| | total | 55.9 min | 397k | 1.44M | 65 | 702 | 57 / 56 | |

Full table, with Gcycles and the EDM step: [timing_table.md](timing_table.md). The perf task-clock totals agree with
`/usr/bin/time` user+sys to ≤ 1 %.

Takeaways:
- **E1 vs E0, the exact stack: 3.9× in CPU-s (total), 3.6× in minimisation, 2.9× in peak RSS.** Two components do the
  work:
  - the per-call factor of !46 + !50 (one HVP + LG ≈ 0.25 F, as measured per call);
  - !43's post-fit memo: E0 runs three dense Hessians (covariance, impacts, hists; 686k CPU-s, 90 min), E1 runs one at
    a quarter of the cost (49k CPU-s, 6.5 min).
- In the minimisation, the !43 memo served 725 of E1's 2701 requested HVPs (27 %). E1's path took more iterations than
  E0's (151 vs 112: !46 round-off changes the trust-constr path), so it executed about as many HVPs (1976 vs 1902).
- **The per-call costs predict the fit costs.** E0's minimisation = 1902 HVP × 3.2k + 129 LG × 1.6k ≈ 6.3M CPU-s
  (measured 6.36M). E1's = 1976 × 0.81k + 179 × 0.44k ≈ 1.67M (measured 1.76M, +5 %). The HVP count therefore sets
  the exact-fit cost, at ~2000 HVPs per cold fit here.
- **GN on this card: in 600 iterations, no SCETlib HVPs and only LGs.** Per evaluation the GN minimisation is cheap
  (G1: 717 LG = 1.17M CPU-s, 0.18× E0's minimisation; G3: 0.20× E1's). But it hits maxiter before converging, so these
  ratios do not price a converged GN fit.
- G1 and G2 follow bitwise-identical paths (same loss to all digits, same counts): !49 is bitwise. G2 is not cheaper
  in CPU-s (1.44M vs 1.17M; the load was higher during G2) but uses 63 GB instead of 192 GB.

### 2. Minimum compared with E0

How to read this:
- Positions are the end-of-minimisation snapshots (`snapshot_fitresults_<V>.hdf5`, the "(converged)" write). Every fit
  has one, including the crashed GN fits.
- σ is from E0's post-fit covariance.
- α_s appears only as a difference in σ; nothing is unblinded.
- Faces are the three NPDomainConstraints rows, as constraint values (slack ≥ 0): CS small-b λ2_ν, TMD large-b cubic,
  TMD all-Y.

| fit | Δloss vs E0 | max \|dx\|/σ (parameter) | Δα_s / σ | scipy end | slacks (CS, TMD large-b, all-Y) | covariance / impacts vs E0 |
|---|---:|---|---:|---|---|---|
| E0 | 0 (367.1377217728) | – | – | status 1, optimality 6.0e-7, barrier 1.3e-6 | 0.0935, 0.0135, 7.39: **no active face** | – |
| E1 | +4.1e-11 | 8.0e-7 | −2.4e-7 | status 1, opt 2.9e-7, barrier 1.3e-6 | 0.0935, 0.0135, 7.39 | σ ratios within 1.0e-6 (α_s 3.8e-8); cov ≤ 2.0e-6 (correlation-scaled); trad/global impacts ≤ 3.0e-7 of the largest; EDM 3.4e-11 vs 3.5e-11 |
| G1 | +0.0582 | 1.24 (λ2; δλ2 +1.13, hq_blend_c −0.52, λ4 +0.51) | −0.014 | status 0 (maxiter 600), opt 0.044, barrier 0.004 | 0.0913, **0.0553**, 20.4 | none (post-fit crashed) |
| G2 | +0.0582 (= G1) | 1.24 (= G1) | −0.014 | = G1 | = G1 | none |
| G3 | +0.0532 | 1.09 (λ2; δλ2 +1.01, λ4 +0.44) | −0.012 | status 0, opt 0.056, barrier 0.004 | 0.0917, **0.0492**, 18.9 | none |

Full printout: [compare_vs_E0.txt](compare_vs_E0.txt).

Takeaways:
- **E1 = E0 to round-off** in position, loss, covariance, impacts and faces. The exact stack is validated at fit level.
- **The GN fits are not converged (maxiter, barrier stall), not on the second minimum.** The interior-point barrier
  stopped at 0.004 (exact fits reach 1.3e-6). The end points are pushed into the interior along the TMD large-b row
  (slack 0.049-0.055 vs 0.0135 at E0), i.e. along the λ2/δλ2/λ4 direction by 1.1-1.2σ. The loss stays 0.053-0.058
  above E0. α_s barely moves (0.012-0.014σ).
- The ad-fit-speed "second minimum" (+5.4 in loss, −1.05σ in α_s, envelope/transition nuisances) is not what happened
  here: Δloss is 100× smaller and the displaced parameters are the NP λs.
- **The post-fit crash follows from that.** At a non-converged interior point with no active face,
  `face_held_covariance` refuses an indefinite Hessian ("this is not a minimum"), so the GN rows have no
  covariance/impacts.

### Physics read
- What this benchmark shows for the analysis: the exact production fit can move to MPH + !43 with no change in any
  quoted quantity (α_s shift 2e-7σ, σ(α_s) unchanged to 4e-8, impacts unchanged). On this card that saves ~3/4 of the
  CPU and ~2/3 of the memory. The cost is set by the number of SCETlib HVPs (~2000 per cold fit), which only a
  converging approximate-curvature minimiser could cut.
- The E0 minimum has no active NP face: all three slacks are positive (TMD large-b 0.0135 is the closest). It is an
  interior minimum, unlike the CT18Z massless nominal fits (knowledge NP note §22, two active faces). The trust-constr
  barrier therefore has to be driven to ~1e-6 to reach it. GN, with indefinite curvature away from the minimum
  (261217-percall-timings: param-model eigenvalues −3757…163), stalls at barrier 0.004 instead. Whether a different
  GN schedule fixes this is `261219-gn-convergence`'s question.
- Caveats: single runs on a shared node; E0's tail ran at load ~400. CPU-s comparisons between variants are good to
  ±10-16 %; instruction counts are exact. The ratios quoted (3.6-3.9×) are well outside that.

---

## Findings

1. Exact stack E1 = MPH + !43 reproduces E0 (F) at fit level to ≤ 2e-6 in every output, at 0.26× the CPU-s
   (1.81M vs 7.06M), 3.98 h vs 15.4 h wall and 67 vs 197 GB peak RSS — (evidence: `timing_table.md`, `compare_vs_E0.txt`).
2. A cold exact fit on this card executes ~2000 SCETlib HVPs (E0 1902, E1 1976 of 2701 requested); per-call costs
   × counts predict the minimisation CPU-s to ≤ 5 % — (evidence: `timing.json`, `/ceph/.../261218_timed_fits/*/counts.txt`).
3. Without !43 the post-fit pays three dense Hessians (covariance, traditional impacts, hists): 90 min of E0's 15.4 h —
   (evidence: E0 log `[timing]` lines).
4. GN (approximate curvature) under trust-constr with NPDomainConstraints does not converge here: maxiter 600 with the
   barrier at 0.004, +0.053-0.058 in loss, 1.1-1.2σ off in the NP λs, α_s within 0.014σ. rabbit's post-fit then
   refuses the indefinite Hessian (no active face) — (evidence: G1-G3 logs, `compare_vs_E0.txt`).
5. Tooling trap: `perf stat -I` exits 0 regardless of its child, so `queue.sh`'s `rc=` lost the GN fits' exit 1; read
   `Exit status` in `time_v.txt` instead. rabbit creates `fitresults_*.hdf5` at start, so "present" ≠ "complete" —
   (evidence: `logs/queue_status.txt` vs `*/time_v.txt`).

---

## Open questions

- L8b (saturated sub-fit timings) not run here.
- A GN number for the benchmark table needs a converging GN fit (`261219-gn-convergence`); the G rows here price only
  600 non-converged iterations.
- Single runs: a repeat of E1 (cheap, 4 h) would give a run-to-run scatter for the fit-level CPU-s.
