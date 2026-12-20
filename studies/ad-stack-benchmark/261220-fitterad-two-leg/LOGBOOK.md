---
title: fitterAD.sh two-leg main fit (default exact 40 → preconditioned exact; --gauss-newton GN 200 → same)
slug: 261220-fitterad-two-leg
study: ad-stack-benchmark
status: done          # active | done | paused | abandoned
created: 2026-12-20
updated: 2026-12-20
owner: study-worker
---

# fitterAD.sh two-leg main fit

**Task:** Make `workflows/fitterAD.sh` run the constrained main fit in two legs by default (leg 1 cold, capped; leg 2
warm exact trust-constr with full-scope spectral preconditioning + the post-fit), with `--gauss-newton` as the GN
variant of leg 1 and `--single-leg` restoring the old call — and does it reach E1's minimum and post-fit on the real
HQ s24 setup?

---

## START HERE (status as of 2026-12-20 10:50)

- **Answer:** done. `fitterAD.sh --constraints` now runs the main fit in two legs by default (exact 40 iterations →
  warm preconditioned exact + post-fit; with `--gauss-newton`, GN 200 → the same). `--single-leg` reproduces the old
  commands byte for byte. Run through the script on the HQ s24 card, both modes land on E1's minimum and reproduce
  E1's post-fit: default 1.62 h / 0.720M CPU-s, `--gauss-newton` 1.07 h / 0.469M, against E1's single call
  3.98 h / 1.81M.
- **Next action:** none for this task. Orchestrator: the extra ~400 s post-fit Hessian under the preconditioner
  (Open questions); push the local commit when Luca agrees.
- **Blocking on:** nothing.
- **Running:** nothing (queue ended 10:29, both runs `Exit status: 0`).

---

## Log

### 2026-12-20
- 10:45 Analysis: `logs/timing_{DEF,GN}.txt` (`scripts/legs_timing.py`), `logs/compare_{DEF,GN}.txt`
  (`scripts/compare_vs_E1.py`, run pinned to node-1 cores 576-607 so it never touched 0-127).
- 10:29 **GN done**, exit 0, 1:04:26. Leg 1 hit maxiter 200 at +0.0993 (= G200 / R200g), leg 2 reached gtol after 28
  iterations (= R200x). Run-average busy: 0-127 95.3 %, HT siblings 0.0 %, rest of node 0 0.5 %, node 1 2.2 %.
- 09:24 **DEF done**, exit 0, 1:37:11. Leg 1 hit maxiter 40 at +0.0785 (= X40c); fitterAD read status 0 and ran the
  preconditioned leg 2, which reached gtol after 51 iterations (= X40x). Run-average busy: 0-127 97.1 %, siblings
  0.0 %, rest of node 0 0.5 %, node 1 2.2 %.
- Noticed: the post-fit of both runs pays one extra dense Hessian (~400 s) that E1 does not. In DEF it sits in
  `save_hists` (407 s; E1 15 s), in GN in `impacts_parms` (401 s; E1 4.4 s). Not chased (Open questions).
- 07:47 Validation queue launched (`scripts/queue.sh DEF GN`): one run at a time on cores 0-127 (`taskset`),
  `numactl --membind=0`, THP off (`261218-timed-fits/scripts/thp_off_exec.py`), `/usr/bin/time -v` around the whole
  `fitterAD.sh` call (no perf), a 30 s CPU/RSS sampler. Pre-start: nothing of ours on the node (only idle monitors),
  0-127 2.4 % busy, siblings 0.0 %, MemFree node 0 435 GB, load 9.7. `nproc` inside reports 1 because the env sets
  `OMP_NUM_THREADS=1` (GNU nproc honours it), the same env as every benchmark run; the affinity is 0-127.
- Environments (`scripts/env_incontainer.sh`, image v69, XRootD-first sitecustomize from `261216-chain-prep`):
  DEF = E1's stack (MPH, py43, `bench-wrem` 12f56654 / rabbit cc42af6). GN = G3's stack (MPH, py4347, `bench-wrem-gn`
  de06f7cd / rabbit a8089e5) for BOTH legs, as a user running `fitterAD.sh --gauss-newton` in one environment would
  (recipe-retime ran its exact legs in E1's stack). Model spec E1's:
  `-f "threads=128 signal_proc=Z -v 4 --freezeParameters lambda4_nu"`, `--constraints --lattice`, no saturated step.
- Status reader checked on existing leg outputs: `R150g` → `0 150 The maximum number ...`, `R150x` → `1 28 gtol ...`,
  missing file → empty, so leg 2 runs (`logs/status_reader_check.txt`). A leg-1 `fitresults_*.hdf5` written with
  `--noHessian --noEDM` does hold `parms` and `minimizer_status`, and its `parms` equal the snapshot's `x` to all
  digits (R150g). Either could seed leg 2; the script uses the snapshot, as 261219-recipe-retime did.
- Dry runs (`--dry-run`, new): `logs/dryrun_modes.txt` (default, `--gauss-newton`, `--single-leg`,
  `--leg1-maxiter 150 --gauss-newton`). `logs/dryrun_single_leg_vs_old.txt`: `--single-leg` prints commands IDENTICAL
  to the pre-change script for 7 mode combinations (constraints ± lattice ± saturated, `--saturated-from`, wall ±
  saturated, plain, wall + tau-continuation + asimov). Non-constraint modes are identical with or without
  `--single-leg`. Against the last COMMITTED script (6ee643a) the only difference is gtol 1e-8 → 1e-6, an uncommitted
  change from an earlier session (261115-tolerance) that was already in the working tree.
- Script change (`workflows/fitterAD.sh`; pre-change copy `scripts/fitterAD.sh.before`). Design choices:
  - Two legs only under `--constraints` (and not with `--single-leg` or `--saturated-from`); the `--wall` and plain
    paths are untouched.
  - Leg 1 = the constrained command without the post-fit, plus `--noHessian --noEDM --minimizerMaxiter N1`
    (+ `--minimizerParamModelCurvature approximate` with `--gauss-newton`), appended after `-f` so they win.
    Writes `fitresults_<PF>_leg1.hdf5` (`_gn` with GN) + `snapshot_fitresults_<PF>_leg1.hdf5`.
  - Leg 2 = the unchanged main command + `--precondition --preconditionParams .* --preconditionBlocks none
    --preconditionTransform spectral --minimizerWarmStart auto --externalPostfit <leg-1 snapshot>`, gtol 1e-6 kept.
    Writes `fitresults_<PF>.hdf5`, so the saturated step is unchanged.
  - Leg 1 converged (scipy status 1 gtol / 2 xtol, read from leg 1's `minimizer_status`): exact → leg 2 is the
    post-fit only (`--noFit` at the snapshot, no preconditioner Hessian paid); GN → leg 2 still runs (only the exact
    curvature certifies a minimum; a warm start at a minimum exits quickly). Unreadable status → leg 2 runs (always
    safe). This branch is NOT exercised by a real run (no cheap leg 1 converges on this card); only the reader is
    checked (R150x).
  - The old `--gauss-newton` block used a param-model token `gauss_newton=1` that the current #806 build no longer has
    (no match in `bench-wrem-gn`). It now uses rabbit's `--minimizerParamModelCurvature approximate`. The script
    refuses `--gauss-newton` with a rabbit lacking that flag, and the two-leg fit with a rabbit lacking #194/#195 (the
    saturated step's check, now one function). `--gauss-newton --single-leg` is refused (GN alone ends off the
    minimum and its post-fit crashes).
  - The old `--gauss-newton` block and the gtol change were uncommitted work in the tree; they go into the same commit.

---

## Result

**What this is.** Two real-data fits run *through* `workflows/fitterAD.sh` (not hand-built rabbit commands), blinded,
on the L5 card (`261217_Z_2D_card_hqs24/.../ZMassDilepton.hdf5`) + the merged HQ s24 cache, `--constraints
--lattice`, λ4_ν frozen, `threads=128`, no saturated step. DEF = the new default (exact leg 1 capped at 40 iterations →
preconditioned exact leg 2 + post-fit) on E1's software stack; GN = `--gauss-newton` (GN leg 1 capped at 200 → the same
leg 2) on G3's stack. Reference: E1 of `261218-timed-fits` (same card, model and stack as DEF, one cold exact call).
Comparability caveats:
- **HARD RULE met** (one run at a time, cores 0-127, membind 0, THP off, siblings 0.0 % busy, rest of the node
  ≤ 2.2 %), the same conditions as E1. But E1's CPU-s are perf task-clock while these are `/usr/bin/time -v` user+sys;
  `261218-timed-fits` found the two agree to ≤ 1 %. Each configuration ran once (no scatter; `261217-percall-timings`
  saw ±10-16 % drift for identical work).
- Per-leg CPU-s come from a 30 s sampler (last sample per process), so they undercount by ≤ 30 s × 128 cores
  ≈ 4k CPU-s each. Totals are exact (time -v).
- Positions are compared as differences in units of E1's post-fit σ (blinded; no absolute α_s anywhere).

**1. Same minimum, same post-fit.** Δloss = loss − E1's (367.1377217728); max |Δx|/σ over all 3733 parameters;
σ ratio = this run's post-fit σ / E1's; impacts = max |difference| / max |E1 value| over the whole impact table.

| run | leg 1 end | leg 2 | Δloss | max \|Δx\|/σ | Δα_s/σ | σ ratio − 1 (max; α_s) | cov max \|ΔC\|/σσ | impacts (trad / global, per-param and grouped) | sat. χ² |
|---|---|---|---:|---:|---:|---|---:|---|---|
| DEF | maxiter 40, +0.0785 | gtol, 51 it | −1.0e-10 | 6.0e-6 (λ4) | +5.9e-7 | 2.7e-5 (λ2); −5e-7 | 5.3e-5 | ≤ 4.1e-6 | 734.28, p 84.99 % (= E1) |
| GN | maxiter 200, +0.0993 | gtol, 28 it | −1.3e-10 | 7.0e-6 (λ4) | −5.6e-7 | 1.3e-5 (λ2); +1e-6 | 2.6e-5 | ≤ 5.2e-6 | 734.28, p 84.99 % (= E1) |

Takeaway: both are E1's point and E1's post-fit to ~1e-5 relative; all result keys E1 has are there (cov, impacts,
global impacts, grouped, EDM 4e-12 vs E1's 3e-11), the constraint values match E1's (no active face), and the ptll
linear χ² is 68.35/39 in all three. Each leg reproduces the hand-built recipe of `261219-recipe-retime` (X40c/X40x,
R200g/R200x: same iteration counts and end losses); GN's exact leg in the GN stack (py4347, rabbit a8089e5) behaves
exactly like R200x in E1's stack.

**2. Cost of the whole `fitterAD.sh` call** (setup per process ~65-72 s included):

| run | leg 1: wall / CPU-s | leg 2 minimisation | leg 2 post-fit | **total wall** | **total CPU-s** | peak RSS | vs E1 (wall; CPU-s) |
|---|---|---|---:|---:|---:|---:|---|
| E1 (single cold exact call) | – | 13875 s, 151 it | 393 s | 3.98 h (14328 s) | 1.81M | 67 GB | 1; 1 |
| DEF (exact 40 → precond) | 2479 s / 303k | 2474 s, 51 it | 808 s | **1.62 h (5831 s)** | **0.720M** | 65 GB | 2.46×; 2.51× |
| GN (GN 200 → precond) | 1151 s / 132k | 1817 s, 28 it | 828 s | **1.07 h (3866 s)** | **0.469M** | 63 GB | 3.71×; 3.86× |

(leg-2 process CPU-s: DEF 413k, GN 333k.) Takeaway: `--gauss-newton` is the cheaper mode by 1.5×; the default buys
2.5× over the old call without GN. Minimisation alone (4881 s DEF, 2899 s GN) matches recipe-retime's X40 (4932 s) and
R200 (2926 s) to 1 %. The post-fit costs ~2× E1's: under the preconditioner one extra dense Hessian (~400 s, ~50k
CPU-s) is computed (in `save_hists` for DEF, in `impacts_parms` for GN), which E1's !43 memo avoided. Without it GN
would be ~0.42M CPU-s (4.3×).

**3. `--single-leg` reproduces the old commands.** In `--dry-run`, `--single-leg` prints exactly the commands of the
pre-change script for 7 flag combinations, including the saturated step (`logs/dryrun_single_leg_vs_old.txt`).

**Physics read.** The minimiser change does not move the result: α_s within 6e-7σ and every parameter within 7e-6σ of
E1, the post-fit covariance and impacts to ≤ 5e-5 relative, the full saturated test identical (p 85 %). That is the
expectation for a convex basin with no active face (constraint values equal E1's), and it is what
`261219-recipe-retime` found with hand-built commands. The new default makes the canonical nominal fit 2.5× cheaper,
and the `--gauss-newton` option 3.9×, with no change to the answer, on this card and model. Caveat for other cards:
the cap 40/200 and the "hand off after the valley" rule were measured on this card only; GN's endpoint is
deterministic, and leg 2 being exact means the end point is a true local minimum, but not necessarily the global
one (compare losses across starts, as for any cold fit).

---

## Findings

1. `fitterAD.sh --constraints` two-leg default and `--gauss-newton` both reach E1's minimum and post-fit through the
   script itself; total 0.720M / 0.469M CPU-s vs 1.81M (2.5× / 3.9×). — (evidence: `logs/compare_{DEF,GN}.txt`,
   `logs/timing_{DEF,GN}.txt`)
2. Under the full-scope spectral preconditioner the post-fit recomputes one dense Hessian (~400 s / ~50k CPU-s) that
   the !43 memo spares a non-preconditioned call; where it lands (hists or impacts) varies between runs. — (evidence:
   `[timing]` lines in `/ceph/.../261220_fitterad_two_leg/{DEF,GN}/run_*.log` vs E1's)
3. The old `--gauss-newton` param-model token `gauss_newton=1` no longer exists in the #806 build; GN is selected by
   rabbit's `--minimizerParamModelCurvature approximate`. — (evidence: grep in `bench-wrem-gn`)
4. A `--noHessian --noEDM` fitresults that stopped on maxiter holds `parms` + `minimizer_status` identical to its
   snapshot; only fits that crash in the post-fit leave meta only. — (evidence: R150g check in Log)

---

## Open questions

- The extra post-fit dense Hessian under the preconditioner (Finding 2): probably a !43 memo miss (the point or the
  direction differs bitwise between the covariance Hessian and the later one when the fitter works in preconditioned
  coordinates). Fixing it would save ~400 s / ~50k CPU-s per fit (GN total 0.469M → ~0.42M). Not chased.
- The "leg 1 already converged" branch is untested on a real fit (only its status reader is). A cheap test: an
  Asimov or small card where an exact leg 1 converges inside N1.
- Production rabbit (WRemnants main's pin fdb007c) has #194/#195 but not `--minimizerParamModelCurvature`, so
  `--gauss-newton` needs the GN rabbit (#244/#251/#250) until those merge; the script refuses it otherwise.
- Bulk outputs: `/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261220_fitterad_two_leg/{DEF,GN}/`.
