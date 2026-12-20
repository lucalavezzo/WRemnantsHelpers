---
title: Per-call timings of every AD-stack group, alone and stacked (L7)
slug: 261217-percall-timings
study: ad-stack-benchmark
status: done          # active | done | paused | abandoned
created: 2026-12-17
updated: 2026-12-18
owner: study-worker
---

# Per-call timings of every AD-stack group, alone and stacked (L7)

**Task:** per call (value+gradient, one HVP, a dense Hessian as the post-fit computes it, peak RSS; plus HVPs
executed vs requested over the scripted stock-minimiser + 3×post-fit sequence), what does each group cost, alone and
stacked, on the real benchmark setup (merged `hq_btqt_s24_261215` cache + the real reco card)?

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---

## START HERE (status as of 2026-12-18 03:00)

- **Answer:** !46 (P) is the big per-call win: LG, HVP and dense Hessian cost 0.23-0.27× F's CPU-s. !49 (M) cuts the
  peak RSS from 192 to 56-58 GB, but per-call time only by 6-13 %, within the noise. !50 (H) alone is not measurable
  in time (it executes 4.6 % fewer instructions per HVP). !43 changes no per-call cost, but post-fit Hessians 2 and 3
  cost 1.2 s instead of 1448 s each, and the scripted sequence executes 80 of 201 requested HVPs (F: 198). The GN
  switch makes an HVP 4 ms instead of 25 s. E1 = MPH+py43: LG 3.5 s / 444 CPU-s, HVP 6.4 s / 806 CPU-s, dense
  Hessian 6.0 min / 45.5k CPU-s, RSS 60 GB, vs F's 12.4 s, 25.3 s, 24 min, 195 GB. Every variant agrees with F
  bitwise, or to ≤ 1.7e-13 for the !46 variants.
- **Caveat:** sequential, one variant at a time on cores 0-127 (node 0), THP off, memory bound to node 0, nothing else
  of ours timing. Concurrent pairs were abandoned (node 1 was 25-47 % slower). Run-to-run CPU-s/cycles scatter for
  identical work is up to 16 % (external memory contention); instruction counts reproduce to 3e-4.
- **Next action:** none (task closed). For L8, see Findings 3-5.
- **Blocking on:** nothing.
- **Running:** nothing (all harness processes, drivers and the monitor have exited; the core registry is empty).

---

## Log

### 2026-12-18
- 02:43 sequential campaign done (12 runs, 22:41 → 02:43); count runs done 23:28. Tables: `table_seq.md` (made with
  `scripts/table.py --runs /ceph/.../261217_percall_timings/runs --tag seq`). The three F references disagree in
  per-call CPU-s by up to 16 % (HVP 3190 / 3286 / 3707 CPU-s at 22:41 / 01:31 / 02:04) at identical instruction
  counts (18376-18381 Ginstr). The 02:04 run's own dense Hessian, 10 min later, matched 22:41 to 0.1 %. So this is a
  transient slowdown with more cycles per instruction. Siblings were idle and nothing else of ours was running: most
  likely memory-bandwidth contention from other users on node 0. → CPU-s ratios carry about ±10 %. Instructions
  measure the work exactly.
- GN check: at the Hessian point the "second-order off" Hessian (PM block) is indefinite (eigenvalues −3757 … 163;
  exact: −50498 … 39460). The GN HVP is parallel to the exact one (cosine 0.996) but 3× shorter. #806's switch drops
  only Σ_n u_n ∂²σ_n, by design (`xsec_backend.second_order` docstring), so the other second-order terms remain.

### 2026-12-17
- 22:41 sequential campaign RESTARTED (first start 22:29 stopped after 10 min) with hardware counters in the harness:
  `perf_event_open` cycles + retired instructions, user space, `inherit=1` (all threads created after the pinning
  are counted, live ones included; tested on a threaded toy). Per call: Gcycles, Ginstructions, effective GHz =
  cycles / user CPU-s. Why: the two F runs on node 0 under identical controls (slot check 22:15, first seq start
  22:29) gave HVP 3555 vs 3160 CPU-s (12 %). CPU-s scales with 1/clock, and the boost clock of a powersave-governed
  EPYC 9965 moves with the node's load (`memmon` saw 1.9-3.5 GHz averages on our core set). First numbers: F HVP
  18380 Ginstr (reproducible to 1e-4), 10.7k Gcycles at 3.32 GHz.
- 22:29 **Sequential campaign** (`scripts/seqrun.sh 0-127 ...`, TAG=seq): F (ref 1), F43, M, P, H, MPH, F lg/hvp
  (mid ref), MPH43, F4347gn, M4347gn, MPH4347gn, F (ref 2). All with `--thp off --membind local --hess-warmup 0`.
  Non-!43 variants take ONE dense Hessian (`calls1`): Hessians 2 and 3 of the post-fit re-execute the same 56 HVPs
  without !43 (F alone: 1388/1385/1382 s), so they add time, not information. !43 variants take 3 (`calls`).
  The HVP counts of the scripted sequence come from count-only runs (`seqonly`, F43 and MPH43) on 192-319, where
  timing is not used; F's counts come from the F-alone run (counts do not depend on memory state). F ref 1 runs
  while the node-1 count runs are live, F ref 2 after: their ratio bounds the cross-node interference.
- 22:15-22:28 **Slot check** (F on 0-127 and F on 192-319 at the same time, THP off, memory bound to the local
  node): node 0 HVP 28.2 s / 3555 CPU-s, LG 13.9 s / 1748 CPU-s; node 1 HVP 41.3 s / 5240 CPU-s, LG 17.4 s /
  2190 CPU-s. Same build, same pinning, both memory-local, HT siblings idle on both (< 1 % busy), node-1 cores at
  ~3.5 GHz. Node 1 has ~1 GB free (page cache of other users' I/O; NFS kworkers sit on node-1 CPUs), node 0 ~240 GB.
  Most likely direct reclaim on every allocation under `MPOL_BIND` and/or I/O memory traffic on node 1 (not
  isolated). CPU-s does NOT protect against this: stalled cycles count as CPU time. → node 1 unusable for timing.
- 22:00-22:10 **First concurrent pair** (F on 0-127, F43 on 192-319, default THP, no binding), stopped by me after
  the lg/hvp block: F_conc HVP 26.6 s / 3350 CPU-s, LG 12.3 s / 1550 CPU-s, i.e. 8-10 % FASTER than F alone;
  F43_conc (same per-call code as F) HVP 28.6 s, LG 14.9 s. `logs/memmon.txt`: F_conc had 27 → 68 GB of transparent
  huge pages (THP) within 7 min, F43_conc 0 GB and 22 of 190 GB on the remote node. On this node THP is `always`
  with defrag `madvise`: a page fault gets a huge page only if one is free at that moment, and khugepaged collapses
  more over time. So the THP coverage depends on the node's memory state at load time and drifts during a run.
  This is probably also the cause of F alone's drift (no THP record exists for that run): LG 13.6 → 12.0 s, HVP 29.1 → 24.7 s after the first ~35 min, with the same
  per-call work (the warm-up and measured Hessians, 1410 vs 1388 s, straddle it).
  → harness options `--thp off` (prctl PR_SET_THP_DISABLE before any allocation) and `--membind local`
  (set_mempolicy MPOL_BIND to the cores' node); per-call THP GB and the end-of-run NUMA split are recorded.
- 19:27 campaign driver `scripts/campaign.sh` queued (PID 3695009): waits for F alone, then pairs on 0-127 | 192-319,
  each pair after the previous one exits; checks MemAvailable ≥ 600 GB before each pair. Modes: `calls` = lg/hvp +
  dense Hessians (1 warm-up + 3 at one point); `full` = + scripted sequence (counts), only for F alone, F43, MPH43
  (the C++-only variants have the same Python-level counts as F: checked through their per-Hessian counts);
  `lghvp` for the M/MPH GN rows. Protocol identical across variants (warm-up kept although it costs ~24 min/variant).
- 19:25 F alone first numbers: per call spread < 1 % in CPU-s and wall; warm-up dense Hessian 1410 s / 178k CPU-s,
  56 of 57 requested HVPs executed. Node load rose 70 → 190 (other users) during the run.
- 18:43 **F alone** launched (`scripts/launch.sh F 0-127 full`, TAG=alone), PID 3609226, log
  `logs/F_alone_261217_184337.log`. Nothing else of ours on the node.
- 18:40 harness copied from `261216-percall-harness/scripts/` into `scripts/` and adapted to the real card (the
  harness had only run on the synthetic gen card):
  1. `percall_bench.py` `build()`: `ft.defaultassign()` after the regularizers/constraints are attached, as
     `rabbit_fit.main` does before a fit. Without it `_compute_lpenalty` refuses ("Regularizers not armed") with the
     LatticeCSTerm attached.
  2. `env_incontainer.sh`: the XRootD-before-TF `sitecustomize.py` (from `261216-chain-prep`) on PYTHONPATH, needed
     for `--lattice` on v69.
  3. `run_bench.sh`: task dir + output `/ceph/.../alphaS/261217_percall_timings/runs/`.
  4. New `launch.sh <variant> <cores> <mode>`: the fixed real-card setup (fitlink cache, the chain-run model-test
     spec: `signal_proc=Z threads=128`, `--regularizationStrength 8 -r LatticeCSTerm LatticeCSTermMapping`,
     `--constraints NPDomainConstraints margin=0`, `--freezeParameters lambda4_nu`) and the variant → paths map of
     `261216-bench-builds`. `--rabbit-args=` needs the `=` form (its value starts with `--`).
  The data are the card's observed data (no `-t -1`, no `set_nobs`), unblinded internally (`do_blinding=False`), but
  no minimisation is run and no parameter value is stored: the per-call cost does not depend on the data.
- 18:45 task created. Node submit82: load 70, 1342 GB available, no other job of ours, registry
  `/tmp/ad-stack-bench-cores/` empty.

---

## Result

**What kind of evidence this is.** These are micro-benchmarks of rabbit's own fit entry points, not fits. The harness
builds the real `Fitter`: the real reco card `261217_Z_2D_card_hqs24` (780 bins, 3733 parameters), the merged
770-bin `hq_btqt_s24_261215` cache, and the chain-run model spec (`signal_proc=Z threads=128`, LatticeCSTerm with
τ = 8, softplus `NPDomainConstraints`, λ4_ν frozen; 57 SCETlib parameters + 2 envelope nuisances fitted). It then
times:
- **LG**: `loss_val_grad`, one SCETlib replay at a new displaced point;
- **HVP**: `loss_val_grad_hessp`, rabbit's revrev HVP; "first" = the first HVP at a point after its LG, "next" =
  further directions at the same point;
- **dense Hessian**: `loss_val_grad_hess`, the `tape.jacobian` the post-fit takes.

The data are the card's observed data, but no minimisation runs and no parameter value is stored. Points and directions
are deterministic (seed 12345, 0.02 displacements), so they are the same for every variant.

Conditions, all runs in the tables:
- one variant at a time, pinned to physical cores 0-127 (NUMA node 0, nproc 128, threads=128), HT siblings ≤ 2 %
  busy;
- transparent huge pages off (`prctl`), memory bound to node 0, so 0.4 GB or less landed off node;
- node load 120-330 from other users.

Medians over 5 LG, 5 HVP-first and 10 HVP-next calls; a warm-up point (1 LG + 3 HVPs) is excluded. The dense Hessian
is ONE call per variant, run without a warm-up. That first call includes the one-time graph trace, which is ≈ 2 % on
F: 1447.6 s measured, against 56 HVPs × 25.3 s = 1417 s.

How the cost columns differ:
- **CPU-s** is the primary metric (Luca), but it is not frequency- or contention-invariant: the identical F HVP took
  3190, 3286 and 3707 CPU-s in three F reference runs spread over the night. Read every CPU-s ratio as ±10 %.
- **Ginstr** (retired user-space instructions, `perf_event_open`, all threads) is the work done. It reproduces to 3e-4
  between runs.
- **Gcyc** (cycles) tracks CPU-s at the effective clock of 3.2-3.4 GHz.

F's ratio base is the mean of its three reference runs (two for the Hessian).

### 1. Per-call cost, variant × call

Bench trees and selection are those of `261216-bench-builds`. py43 = the build's `scetlib_tf.py` + !43; py4347 = +
!43 + !47. The GN rows run on rabbit-gn + WRemnants #806 with the SCETlib second-order term switched off (`core.second_order(False)`).

| variant | LG CPU-s (wall s) | LG Ginstr | HVP first / next CPU-s (wall s) | HVP next Ginstr | dense Hessian CPU-s (wall) | HVP exec/req per Hessian | peak RSS GB | CPU-s / F: LG, HVP, Hess |
|---|---|---|---|---|---|---|---|---|
| **F** (refs 22:41 / 01:31 / 02:04) | 1560 / 1683 / 1807 (12.4-14.3) | 9866 | 3196 / 3187 … 3706 / 3708 (25.3-29.2) | 18378 | 182 406 / 182 563 (24.1 min) | 56/57 | 195 | 1 (±8 %), 1, 1 |
| F + py43 (!43) | 1534 (12.2) | 9867 | 3152 / 3138 (25.1) | 18384 | 190 113 (25.1 min); Hessians 2, 3: 34, 27 CPU-s (1.2 s) | 56/57, then 0/57, 0/57 | 196 | 0.91, 0.93, 1.04 |
| M (!49) | 1578 (12.6) | **8203 (0.83×)** | 2936 / 3011 (25.0) | 18367 | 171 588 (23.9 min) | 56/57 | **58** | 0.94, 0.88, 0.94 |
| P (!46) | **393 (3.1)** | 3329 (0.34×) | **875 / 876 (7.0)** | 5073 (0.28×) | **48 966 (6.8 min)** | 56/57 | 194 | **0.23, 0.26, 0.27** |
| H (!50) | 1637 (12.9) | 9869 | 3283 / 3265 (25.7-25.9) | 17525 (0.954×; first 18031) | 187 502 (24.7 min) | 56/57 | 194 | 0.97, 0.96, 1.03 |
| MPH | 435 (3.5) | 1668 (0.17×) | 827 / 806 (6.4-6.6) | 4262 (0.23×; first 4769) | 45 388 (6.0 min) | 56/57 | 60 | 0.26, 0.24, 0.25 |
| **MPH + py43 (E1)** | 444 (3.6) | 1668 | 827 / 805 (6.4-6.6) | 4262 | 45 507 (6.0 min); Hessians 2, 3: 31, 33 CPU-s (1.2 s) | 56/57, then 0/57, 0/57 | 61 | 0.26, 0.24, 0.25 |
| F + py4347, GN on (G1) | 1713 (13.5) | 9864 | **0.08 / 0.07 (0.004-0.005 s)** | 0.06 | **36 (3.5 s)**, GN Hessian | 0/0 (no SCETlib HVP) | 191 | 1.02, ~0, ~0 |
| M + py4347, GN on (G2) | 1775 (14.1) | 8203 | ≈ 0 (0.004 s) | 0.06 | not run | — | 55 | 1.05, ~0, — |
| MPH + py4347, GN on (G3) | 445 (3.5) | 1668 | ≈ 0 (0.004 s) | 0.06 | not run | — | 55 | 0.27, ~0, — |

Takeaways:
- !46 alone buys a factor 3.6-4.3 on every call. Instructions fall to 0.28-0.34× F, and CPU-s falls slightly more.
- !49 cuts the resident memory to 30 % of F (setup 99 s / 6.8k CPU-s against 128 s / 12.6k). Its LG does 17 % less
  work; its HVP does the same work.
- !50 alone: the HVP at a point it has already seen does 4.6 % less work, but the CPU time does not move.
- The stack is multiplicative where it should be. MPH ≈ P × (M's LG saving) × (!50's saving, larger on top of !46:
  HVP-next 5073 → 4262 Ginstr, −16 %). So **E1 costs one quarter of F per call** and 0.3× the memory.
- With the GN switch the minimiser's HVP no longer calls SCETlib at all (0 executed, 4 ms). What remains of a GN
  minimisation step is the LG.

Agreement with F (first F reference; saved loss, gradient, 2 HVPs per point, param-model block of the dense Hessian;
max |Δ| / max |F|):
- F+py43, M, H and the other F references: bitwise everywhere.
- P, MPH, MPH+py43: loss bitwise, gradient 7.3e-14, HVP 1.7e-13, Hessian block 4.6e-14. This is !46's round-off,
  inside `261216-bench-builds`' Jacobian ≤ 8e-13 and HVP ≤ 2.3e-11.
- GN rows: loss and gradient bitwise. HVP and Hessian differ by construction, by O(1) at this point.

No mismatch. Full table with spreads, Gcycles, GHz and per-run conditions: [table_seq.md](table_seq.md).

### 2. HVPs executed vs requested over the scripted sequence (!43)

The scripted sequence: 4 minimiser iterates × 6 CG HVPs; every 2nd trial step is rejected, which re-requests the first
3 directions; then 3 post-fit dense Hessians at the final point. That makes 30 `hessp` calls + 3 × 57 Hessian
requests = 201. Counts do not depend on timing conditions.

| variant (run) | HVPs requested | HVPs executed | of which CG / post-fit (56+56+56 or 56+0+0) | est. SCETlib CPU-s of the sequence (exec × per-call median + 9 LG replays) |
|---|---|---|---|---|
| F (F alone, 18:43) | 201 | 198 | 30 / 168 | 646k |
| F + py43 (count run, node 1) | 201 | **80** | 24 / 56 | 266k |
| MPH + py43 (count run, node 1) | 201 | **80** | 24 / 56 | **68k** |

Takeaway: !43 removes the 2nd and 3rd post-fit Hessians entirely (0 of 57 executed, 1.1-1.3 s of rabbit-side work each)
and serves the 6 directions CG re-requests after a rejected step, which F's 2-entry memo cannot hold. The C++ groups do
not change the counts; their per-Hessian counts are all 56/57. The 57th request is a duplicate direction, served
even by F. On the post-fit alone, 3 Hessians cost F 547k CPU-s (72 min wall), F+py43 182-190k (24 min), and E1 45.5k (6 min).

### 3. Alone vs concurrent: the interference check, and why the campaign is sequential

| comparison | LG CPU-s | HVP CPU-s | read |
|---|---|---|---|
| F alone (18:43, default THP) vs F concurrent (21:53, default THP, F+py43 on 192-319) | 1720 vs 1550: alone/conc = **1.11** | 3692 vs 3350: **1.10** | the concurrent run was FASTER: its load landed with 27 → 68 GB of huge pages; not interference |
| same build, same time: F on 0-127 (node 0) vs F on 192-319 (node 1), both THP off + bound locally | 1748 vs 2190 (node1/node0 = 1.25) | 3555 vs 5240 (1.47) | node 1 had ~1 GB free (other users' page cache); its NFS kworkers sit on node-1 CPUs. The slots are not equivalent, so rule 4 forbids splitting compared variants across them |
| sequential F refs: 22:41 (our count runs live on node 1) vs 01:31 / 02:04 (node 1 idle) | 1560 vs 1683 / 1807 | 3190 vs 3286 / 3707 | our node-1 jobs show no measurable effect; drift of up to 16 % in the environment dominates |

Takeaway: on submit82 tonight, the memory state (THP coverage, free memory per node) and external contention moved
per-call cost by 10-47 %. Concurrent pairs on the two NUMA slots would have put a 25-47 % slot bias between compared
variants. Hence the sequential campaign on one slot (HARD RULE 3: "redo sequentially"), with F repeated three times.
Ratios far from 1 (P, MPH, !43 counts, GN) are robust to this. Ratios within ±10 % of 1 (M's time, H, F+py43's
per-call) are not resolved in CPU-s; the instruction column resolves them.

### Physics / engineering read

- Per call, the SCETlib work splits into the PDF-member blend that clad differentiates on the tape and everything else.
  !46 moves the blend off the tape and removes ~72 % of the HVP instructions and ~66 % of the LG. That is the
  dominant cost of an F fit, and E1's factor 4 comes almost entirely from it.
- !49's gain is memory, not time. It removes ~135 GB of the 192 GB resident set, presumably the per-muF-slot rule
  caches it shares (not decomposed here). Two fits then fit in the memory one needed, or a fit runs on a smaller
  node. Its LG saving (−17 % instructions) is the cheaper
  muF replay at a displaced point.
- !50 reuses fixed-order Hessian columns at the same point. On F the fixed-order part is a small share of an HVP
  (−4.6 %). On top of !46 it is −16 %, because the PDF blend no longer dominates. The time gain is real only in the
  stack.
- !43 is a pure count effect, bitwise: in a post-fit it is worth 2 × 56 HVPs, which is 2 × 24 min on F and 2 × 6 min on
  E1.
- Where E1's time goes now:
  - an HVP is 1.8 LG (6.4 vs 3.5 s);
  - a dense Hessian is 56 HVPs (6 min); the 3733-row `tape.jacobian` itself adds ≈ 1.2 s;
  - the setup (cache load + first evaluation) is 48 s.

  An exact trust-region fit therefore costs ≈ n_iter × (3.5 s + n_CG × 6.4 s) plus 6 min of post-fit. A GN fit (G3)
  costs ≈ n_iter × 3.5 s (HVPs are free) plus the same exact 6 min post-fit, so GN pays off only if it does not need
  many more iterations: L8 answers that. Caveat for GN: with the switch off, the Hessian at this off-minimum point is
  NOT positive semi-definite (eigenvalues −3757 … 163 in the param-model block). The switch drops only Σ u ∂²σ, and
  the curvature from the other non-linear pieces of the loss stays.

---

## Findings

1. **!46 is the per-call speed-up (×3.6-4.3 on LG, HVP, dense Hessian); !49 is the memory reduction (192 → 56-58 GB
   RSS, setup ×2 cheaper); !50 alone is not measurable in time (−4.6 % HVP instructions); !43 is counts only (80 vs
   198 executed HVPs over the sequence; post-fit Hessians 2-3 free).** E1 = 0.24-0.26× F per call and 0.3× memory. — (evidence: `table_seq.md`, JSONs in `/ceph/.../261217_percall_timings/runs/*_seq_*.json`, `*_cnt_*.json`, `F_alone_*.json`)
2. GN switch on: the minimiser HVP makes no SCETlib call (4 ms vs 25 s); GN dense Hessian 3.5 s. The "second-order
   off" curvature is indefinite away from the minimum (−3757 … 163). — (evidence: `F4347gn_seq_*.json`, Log 12-18)
3. **On submit82 the two 128-core NUMA slots are not equivalent.** Node 1 ran the same F 25-47 % slower; it had ~1 GB
   free memory against node 0's 240 GB. Do not compare variants across slots, and expect L8 concurrent fits on
   192-319 to be slow. — (evidence: `F_slotchk_*.json`, `logs/memmon.txt`)
4. **Transparent huge pages (`always`, defrag `madvise`) make a 190 GB load's speed depend on the node's memory state:**
   27 → 68 GB of THP within minutes in one run, 0 GB in another; 8-11 % per-call difference. Benchmarks should run with THP
   off (or a recorded THP state) and memory bound to the local node. The harness now has `--thp off --membind local`.
   — (evidence: `logs/memmon.txt` 22:04-22:10, F_alone vs F_conc logs)
5. **CPU-s is not a stable cost metric on a shared node.** Identical work (same instruction count to 3e-4) took up to 16 %
   more CPU-s / cycles from one hour to the next, with idle HT siblings. Retired instructions (`perf_event_open`, user
   space, inherited to all threads; allowed at `perf_event_paranoid` = 2, and `perf` is in the v69 image) measure the
   work exactly. For L8, run the fits under `perf stat -e cycles:u,instructions:u` to get the same. — (evidence: the
   three `F_seq` runs in `table_seq.md`)
6. `tape.jacobian` over the 3733 parameters, without the SCETlib rows (the !43 Hessians 2-3), costs 1.1-1.3 s. That is
   much less than the ~13 ms/row (49 s) the earlier `scetlib_tf.py` note assumed. — (evidence: F43/MPH43 `hess_2/3`)
7. Harness changes needed for the real card (in this task's copy, `scripts/`): `ft.defaultassign()` after attaching
   regularizers/constraints (otherwise LatticeCSTerm refuses: "not armed"); the XRootD-first `sitecustomize`; memory
   controls; perf counters. No build needs a fix. — (evidence: `scripts/percall_bench.py`, Log 12-17 18:40, 22:41)

---

## Open questions

- Is the GN curvature's indefiniteness at off-minimum points a problem for the GN minimiser (rabbit-gn's trust region
  copes with indefinite models, but the "GN is PSD" intuition does not hold here)? Only L8 can say.
- Where exactly the "other" second-order curvature comes from under the GN switch (normalisation by the gen total,
  the scale envelope, the lattice term, the softplus constraints) was not decomposed.
- G2/G3 GN dense Hessians were not timed (lghvp only). It is the same code path as G1's 3.5 s and not used by a
  post-fit, which takes the exact Hessian.
- The 16 % environment drift was attributed to external memory contention by elimination (idle siblings, no job of
  ours, same instructions). Not proven: no uncore/bandwidth counters (paranoid 2).
- The fit's real call mix (n_iter, n_CG per iterate, rejections) for the scripted sequence is a stand-in. L8's logs
  give the real one.
