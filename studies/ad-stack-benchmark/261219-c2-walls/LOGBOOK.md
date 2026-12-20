---
title: C² soft walls + trust-krylov for the softplus NP rows (exact and GN, MPH)
slug: 261219-c2-walls
study: ad-stack-benchmark
status: done
created: 2026-12-19
updated: 2026-12-19
owner: study-worker
---

# C² soft walls + trust-krylov for the softplus NP rows (exact and GN, MPH)

**Task:** With all three softplus NP conditions as C² soft walls (`NPDampingWall`, union row given a `scale=`) and trust-krylov, do the exact (D-exact = MPH + py43) and Gauss-Newton (D-GN = MPH + py4347, `--minimizerParamModelCurvature approximate`) fits on the full MPH stack converge to the exact minimum (loss 367.13772, E0/E1), and how fast, compared with trust-constr + hard constraints (E1, G3) and trust-krylov without constraints (CE, CG of `261219-gn-convergence`)?

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---

## START HERE (status as of 2026-12-19 14:45)

- **Answer:** **No.** With C² walls on all rows, trust-krylov does not reach the exact minimum from a cold start,
  exact or GN. D-exact gets stuck crawling on the union row's λ4 face at **+220** in loss (stopped by me at it 171,
  1.3 h). D-GN hits maxiter 600 at **+254**, wall inactive, the same as the unwalled CG. The C² code works (wall
  exactly 0 inside, C² at the corner, tests pass). The slow part is cold trust-krylov on this setup, not the
  constraint handling.
- **Next action:** none in this task. For the orchestrator: decide whether walled trust-krylov stays a candidate.
  One candidate is a warm leg from a trust-constr / GN endpoint, which this task did not test. Also: Luca/Arne to
  review the diff ([c2_union_scale.diff](c2_union_scale.diff)).
- **Blocking on:** nothing.
- **Running:** nothing. Both runs have ended; the launchers have exited and the core claims are released.

---

## Log

<!-- Newest first. What was tried, what happened, why — with an evidence path. -->

### 2026-12-19
- 10:05 Read the study logbook, `261219-constraint-options` (Result §1: the union row is C² as a penalty once it has a
  `scale`), `261219-gn-convergence` (its slots/queue; not touched).
- 10:15 **Code**, local only. Two worktrees, one per stack, each = its benchmark tree + one commit:
  - `/work/submit/lavezzo/alphaS/bench-wrem-gn-c2`, branch `bench-wrem-gn-c2` = `bench-wrem-gn` de06f7cd + **4c4c7ba5**,
    rabbit submodule at a8089e5 (same as `bench-wrem-gn`: main cc42af60 + #244/#251/#250). For D-GN.
  - `/work/submit/lavezzo/alphaS/bench-wrem-c2`, branch `bench-wrem-c2` = `bench-wrem` 12f56654 + **480b7c75** (the
    same commit cherry-picked, clean), rabbit cc42af60 (as `bench-wrem`). For D-exact, so that D-exact differs from
    E1/CE only by the wall.
  - The change (diff: [c2_union_scale.diff](c2_union_scale.diff)): `damping_conditions` gives the softplus union row
    `scale = 2·b_max⁴·SOFTPLUS_UNION_QUARTIC_SCALE = 12.6⁴ = 2.52e4` (ramp width d = 1e-3/scale = 3.97e-8 in g units);
    `NPDampingWall` no longer refuses `tanh_2_softplus`. The zero-margin requirement stays: it lives in
    `damping_conditions` (raises for margin ≠ 0 on the softplus model) and applies to both the wall and the hard rows.
    `_for_constraints` is now unused (kept, to keep the diff minimal).
  - Tests: new `scripts/tests/test_np_softplus_wall_c2.py` (7 tests), `test_np_softplus.py` refusal test reduced to the
    ymax refusals. `pytest test_np_softplus_wall_c2.py test_np_softplus.py test_np_damping_wall_c2.py`: 15 passed,
    1 skipped (SCETlib parity, no `scetlib_qT` in the plain container; pre-existing) in BOTH trees. Container
    black/isort/flake8 (CI flags, line 88) clean; committed inside the container (hook ran).
  - Process note: a first test version evaluated 16k points one tape each and ran >10 min on 8 HT-sibling cores
    (576-583, siblings of S1's 192-199) before I killed it; vectorised (one tape per circle) it takes ~1 min.
- 10:34 **Runs** queued (`scripts/runs.sh`, `scripts/fit_incontainer.sh`, `scripts/launch.sh`). Command = the CE/CG
  command of `261219-gn-convergence` (fitterAD.sh's `--wall` main call: trust-krylov, cold full-scope spectral
  preconditioner, rabbit defaults earlyStopping 20 / maxRestarts -1, lattice term, `--regularizationStrength 8`,
  λ4_ν frozen, threads=128, `--noHessian --noEDM`, snapshot) **+ `-r NPDampingWall NPDampingMapping margin=0`**, and
  `--minimizerMaxiter 600` for both (CG has 1500). Same card/cache/environment recipe (shim, THP off, numactl,
  perf stat, time -v, 30 s sampler). Outputs `/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261219_c2_walls/<run>/`.
- 10:45 `scripts/analyze_plot.py` (via `analyze.sh`) tested on the references: E1 rows (0.0935, 0.0135, 7.39) and
  wall penalty 0, as in `261219-constraint-options`. CE at it 125 (52 min) is at loss +41.4 at an **unphysical** point
  (cubic −0.0023, union −0.0014; the C² wall would charge 65 there): the unwalled path leaves the region.
- 13:01 CE ended (213 it, loss 369.28 per its log; not my run, not analysed here), gn-convergence's S1 worker exited
  with an empty queue. 13:02:41 **D-exact started on S1** (cores 192-319, membind 1; load 300 / 360 / 376, MemFree node0
  324 GB, node1 281 GB). Arming OK: `[NPDampingWall] 4 active condition(s)` (λ4_ν ≥ 0 on the frozen λ4_ν = 0, λ2_ν ≥ 0,
  the TMD cubic, the all-Y union), λ_inf = 1 and λ_inf_ν = 2 held.
- 13:28:48 **D-GN started on S2** (cores 128-191 + 320-383, `--interleave=0,1`: 64 cores per NUMA node, so its
  wall/CPU-s carry a cross-NUMA penalty that G3 (0-127, membind 0) did not have; load 379 / 390 / 387). Armed the same
  4 rows.
- 13:50-14:10 mid-run look (snapshots of 13:43/13:45 through `analyze.sh`):
  - D-exact (it 71 → 111, 36 → 54 min): loss 588.0 → 587.59 (**+220** above the minimum), crawling by 4e-4 to 7e-4 per
    iteration in an alternating pattern, with runs of rejected steps after each radius growth. Its point sits **on the
    λ4 face of the union row on the wrong side**: λ4 = 0.0000 (row value 1.7e-8, i.e. inside the ramp width d = 4e-8),
    δλ2 = −0.0143 (b < 0), λ2 = −0.864 (L2(0) ≈ 0, so the cubic row is also at 2.6e-8). That is the edge of the
    unphysical basin CE went into (CE: δλ2 < 0 and λ4 < 0): the wall stops it there instead of letting it through,
    as intended, but the minimiser then crawls along the face. Penalty at the snapshot 0.0 (rows ≥ 0).
  - D-GN (it 221 → 454): loss 802.7 → 651.3, still descending, far from the face (rows 0.138 / 1.86 / 5.59).
- 14:20 D-GN ended: `Exit status: 0`, `Maximum number of iterations has been exceeded` (600), loss 621.48. 14:29 I
  **stopped D-exact by SIGTERM** at it 171 (snapshot "signal-SIGTERM" written, `Exit status: 143`). Reason: it had
  crawled 587.578 → 587.559 over its 137 → 170 at ~6e-4 per iteration. Extrapolated to maxiter 600, that is ≈ −0.25,
  i.e. still +220 at the end, for ~3 h more of 128 cores. CE and CG of `261219-gn-convergence` also ended as SIGTERM
  (`Exit status: 143`, killed by their owner at 213 / 557 it), so their numbers are snapshots, not terminations.
- Orchestrator note (12:05): perf stat's rc is always 0 and rabbit writes fitresults at start, so success is read from
  `time -v`'s `Exit status` and the log; these runs use `--noHessian --noEDM`, so the post-fit "not a minimum" crash
  cannot occur here, and a non-minimum endpoint will show up only in the loss/rows.

---

## Result

**What this is.** Two cold minimisations (no post-fit) on the real card (α_s blinded; losses are blinded-family
consistent across all six runs, which share card, cache, lattice term, frozen λ4_ν and threads=128). The fits are:

- **D-exact:** E1's stack (MPH + py43, rabbit main).
- **D-GN:** G3's stack (MPH + py4347, `--minimizerParamModelCurvature approximate`).

Both use trust-krylov with a cold full-scope spectral preconditioner (fitterAD's `--wall` main call) and the NP rows
as the C² soft wall (`NPDampingWall`, τ = 8). They have **no hard constraints**, and differ from CE/CG of
`261219-gn-convergence` only by the wall.

The union row gets its C² ramp from a local commit (below). Timing caveats:

- D-GN ran on S2 (64 cores on each NUMA node, interleaved memory). G3 ran on 0-127 with membind 0, so D-GN carries a
  cross-NUMA penalty. Timings are secondary here.
- D-exact was stopped by me at it 171, and CE/CG were killed by their owner, so those three endpoints are snapshots.
- "minimisation wall" = rabbit's `fitter.minimize()` timer, or the last iteration's `elapsed` for killed runs. It
  excludes the ~535 s preconditioner Hessian that the trust-krylov runs pay first.

Reference: the exact minimum is 367.13772 (E0 = E1). Definitions:

- Δloss = endpoint loss − 367.13772.
- max |dx|/σ is the largest parameter offset from E1's minimum, in E1 post-fit σ.
- The rows are the three NP conditions at the endpoint: λ2_ν ≥ 0, the TMD cubic 3λ∞²λ4 + L2(0)³ ≥ 0, and the all-Y
  union g ≥ 0.
- The wall penalty is Σ P(−row; d_row)·e^{2τ}, recomputed from the endpoint's physical λ with the committed rows and
  scales (`scripts/analyze_plot.py`).

| run | minimiser / rows | end | it | min. wall | CPU-s (total job) | Δloss | rows (λ2_ν, cubic, union) | wall penalty | max \|dx\|/σ vs E1 (param); α_s |
|---|---|---|---|---|---|---|---|---|---|
| **D-exact** | trust-krylov + C² wall | stopped (SIGTERM) | 171 | 1.29 h | 6.46e5 | **+220.42** | 0.104, **−6.1e-6, −4.1e-6** | 4.7e-4 | 20.5 (hq_mum_c); −9.2 |
| **D-GN** | GN trust-krylov + C² wall | maxiter 600 | 600 | 0.83 h | 3.64e5 | **+254.34** | 0.104, 1.97, 3.23 | **0** | 37.3 (hq_mum_b); −10.4 |
| E1 | exact trust-constr + hard rows | gtol | 151 | 3.85 h | 1.80e6 | −2e-8 | 0.093, 0.0135, 7.39 | 0 | 0 |
| G3 | GN trust-constr + hard rows | maxiter 600 | 600 | 0.80 h | 3.94e5 | +0.053 | 0.092, 0.049, 18.9 | 0 | 1.09 (λ2); −0.01 |
| CE | exact trust-krylov, no rows | killed | 213 | 3.1 h | 1.43e6 | +2.14 | 0.092, 0.017, 0.83 | (0) | 1.99 (λ2); +0.14 |
| CG | GN trust-krylov, no rows | killed | 557 | 0.8 h | 3.38e5 | +262.1 | 0.105, 1.96, 3.25 | (0) | 37.6 (hq_mum_b); −10.5 |

Takeaway: neither walled run is anywhere near the minimum: Δloss is 220-254, where the criterion is 1e-4. α_s is
9-10σ off. So the time-to-converge question has no answer: neither run converged at all.

![loss minus the exact minimum vs minimisation wall time, six cold fits](loss_vs_walltime.png)

*Loss − 367.13772 vs minimisation wall time (log scale). Caveats: the wall time excludes the trust-krylov
preconditioner (~9 min); D-GN ran cross-NUMA; D-exact, CE and CG are cut by SIGTERM, not converged. The same against
iteration: [loss_vs_iteration.png](loss_vs_iteration.png).* Takeaway: the three trust-krylov runs (exact, with or
without the wall) and the two GN trust-krylov runs all stall 2-260 above the minimum. Only trust-constr (E1) gets
there.

**What happened in each walled run.**

- **D-exact is caught on the wrong side of the union corner.** By ~25 min it sits at λ4 = 0 (−2e-6), δλ2 = −0.014
  (b < 0), λ2 = −0.866 (so L2(0) ≈ 0 and the cubic row is also ≈ 0). That is the boundary of the unphysical basin
  that CE crossed. CE was at λ4, δλ2 < 0 (both rows −0.002) at it 125, then came back out to +2.1. The wall stops
  D-exact there, as designed: it penetrates 6e-6 in row units, 150 ramp widths, so it is held by the x² part of the
  wall at a penalty of 5e-4. trust-krylov then crawls along the face at 4e-4 to 7e-4 per iteration: radius growth,
  a few rejected steps, tiny alternating steps. That is the §21 face limit-cycle shape. The ramp is C², but d = 4e-8
  is far below the step length, so trust-krylov's quadratic model still sees a curvature jump of
  2e^{16}·|∇g|² ≈ 1.8e7 across the face. C² by itself did not stop the crawl here.
- **D-GN never touches a face at its endpoint** (rows 0.10 / 1.97 / 3.23, penalty exactly 0). It ends where the
  unwalled CG ends: 621.5 at it 600 vs CG 629.9 / 629.3 at it 557, with the same NP point (λ4 ≈ 0.65, λ2 ≈ 0.11) and
  the same 37σ offset in hq_mum_b. The paths differ in detail (it 100: 1877 vs 976). So for GN the wall is
  irrelevant. GN + trust-krylov from a cold start is simply slow: hundreds of iterations, far from the minimum. That
  is the CG result again, not a wall effect. Whether the wall was touched along the path is not recorded (rows are
  only computed at the snapshots).

**Code (local, not pushed; for Luca/Arne to review):** [c2_union_scale.diff](c2_union_scale.diff).

- `bench-wrem-gn-c2` 4c4c7ba5 and the same commit as 480b7c75 on `bench-wrem-c2`.
- The softplus union row gets `scale = 2·b_max⁴·SOFTPLUS_UNION_QUARTIC_SCALE = 12.6⁴ = 2.52e4`, so d = 3.97e-8.
  Justification: on its λ4 face (b < 0) g ≈ q = λ4/0.5. There L2 → 0 at large |Y|, and the TMD exponent at b_max is
  2·b⁴·λ4, i.e. b_max⁴ per unit g. This is the same "NP exponent per unit of row at b_max" convention as the other
  rows. The b face has no exponent per unit b (its violation sits at |Y| → ∞), so this one scale serves the whole row.
- The `NPDampingWall` refusal for `tanh_2_softplus` is removed. Zero margin is still required (`damping_conditions`
  raises otherwise, for wall and hard rows alike).
- New test `scripts/tests/test_np_softplus_wall_c2.py`, 7 tests:
  - the scale;
  - at the corner, P, ∇P and the Hessian are exactly 0, scale as r³, r², r on circles r = 1e-1…1e-4·d, the Hessian is
    continuous around the circle (the largest step shrinks ∝ the angle step), and it is exactly 0 in the allowed
    region;
  - across both faces away from the corner, the Hessian → 0 from both sides, and is 2 beyond the ramp;
  - the TF Hessian equals the FD Hessian;
  - relu² negative control: the Hessian jumps and does not shrink;
  - the armed wall on a softplus card: 4 rows, all C²;
  - the penalty and gradient are exactly 0 at 400 random interior points.
  
  15 passed, 1 skipped (the pre-existing SCETlib parity test) in both trees; container black/isort/flake8 clean.

**Physics read.** The physical NP region does not bind at the minimum: E1's rows are 0.093 / 0.0135 / 7.39, so the
wall is exactly zero there, and a walled fit that reached it would give E1's answer. The task's code result stands:
with the scale, the union row is a valid C² penalty, and the corner is not an obstacle in principle.

But the minimiser's path matters. From the cold anchor (λ4 = 0.4, δλ2 = 0), exact trust-krylov heads into the
λ4 < 0, δλ2 < 0 quadrant, the unphysical basin of `np_wall_local_minima` and the cache's untrusted region. CE goes
through it and comes back. With the wall, D-exact is stopped at its boundary and crawls along it, hundreds of loss
units up.

Predictions from `261219-constraint-options` §6 that this contradicts:

- "walls + trust-krylov: no plateau, clearly faster than E1": wrong for cold fits on this card. The bottleneck is
  trust-krylov itself (CE without any wall is +2.1 after 3.1 h; E1 is converged by 3.85 h) plus the face crawl the
  wall adds.
- "CG converging would show GN's failure is the barrier": CG and D-GN both stall at +250-260, so GN + trust-krylov
  fails with or without constraints.

trust-constr with hard rows (E1) is the only cold configuration here that reached the minimum. A walled trust-krylov
**warm** leg (from G3's or B1's endpoint, which lie inside the region) is the configuration the design note actually
needs, and it was not tested.

## Findings

1. The softplus union row g = b + q + hypot(b, q) is a C² penalty at its corner with the C² ramp, given a scale
   (b_max⁴ = 2.52e4, from its λ4 face). The wall is exactly 0 inside the region, and the tests show the r³/r²/r
   scaling and the corner continuity. (evidence: `scripts/tests/test_np_softplus_wall_c2.py` in
   `/work/submit/lavezzo/alphaS/bench-wrem-gn-c2`, [c2_union_scale.diff](c2_union_scale.diff))
2. Cold exact trust-krylov with C² walls gets caught on the union row's λ4 face on the b < 0 side (the edge of the
   unphysical basin) and crawls there: +220 after 171 it / 1.3 h. The C² ramp (d = 4e-8) is far narrower than the
   trust-region steps, so it does not prevent the face crawl. (evidence: `table.json`, `logs/fit_Dexact.log`)
3. GN + trust-krylov stalls at +250-260 after ~600 it from a cold start, with or without the wall (D-GN 621.5 at
   it 600, CG 629.3 at it 557, same NP point). The wall plays no role in GN's failure. (evidence: `table.json`,
   [loss_vs_iteration.png](loss_vs_iteration.png))
4. The unwalled exact trust-krylov path (CE) crosses the unphysical λ4 < 0, δλ2 < 0 quadrant (it 125) on its way down.
   A wall that forbids that crossing changes the path, not just the endpoint. (evidence: CE snapshot rows at 10:45 in
   ## Log; the final CE rows in `table.json`)

---

## Open questions

- Walled trust-krylov as a **warm** leg (from G3 / B1 / A's endpoints, all inside the region): does it reach
  367.13772 quickly with the wall exactly 0? This is the configuration `261219-constraint-options` §4 recommends, and
  the only one where the wall's stiffness would not be tested by a face.
- Would a wider ramp (larger NP_WALL_C2_DELTA for this row, or a softer τ) stop the face crawl in D-exact, and at what
  leak? Not tried (it changes the wall's physics convention, a decision for Luca).
- Why does cold trust-krylov (CE, no wall) stall at +2 after 3 h, when E1's trust-constr converges? Possibly the
  preconditioner built at the anchor (17 negative eigenvalues there). That belongs to `261219-gn-convergence`.
