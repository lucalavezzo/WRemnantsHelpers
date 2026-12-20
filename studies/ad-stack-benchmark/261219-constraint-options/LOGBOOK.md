---
title: How to impose the NP physicality constraints efficiently (design note)
slug: 261219-constraint-options
study: ad-stack-benchmark
status: done
created: 2026-12-19
updated: 2026-12-19
owner: study-worker
---

# How to impose the NP physicality constraints efficiently (design note)

**Task:** What is the most efficient correct way to impose the NP physicality constraints (the three
`NPDomainConstraints` rows of the `tanh_2_softplus` model) in the AD fit, so that the minimiser does not spend hours
on trust-constr's barrier plateau and Gauss-Newton (GN) can converge? A design note: no fits, no code changes.

---

## START HERE (status as of 2026-12-19 10:00)

- **Answer:** use the C² soft wall with trust-krylov (option 1), with an exact-curvature tail after GN and a
  feasibility check at the end (option 4), and keep trust-constr only for a fit that ends on a face. The minimum is
  interior, so a C² penalty that is exactly zero inside the region gives exactly the same minimum, with no barrier.
  The union row's corner is not a real obstacle: P(−g) with the C² ramp is C² at the corner, because near the corner
  it is homogeneous of degree 3. Today the row just has no `scale`, so it falls back to relu². This is ~10 lines plus
  tests, and needs Luca's and Arne's OK on lifting the #807 refusal.
- **Next action:** none in this task. For the orchestrator: read CE/CG of `261219-gn-convergence` against the
  predictions in Result §6, then decide whether to commission the WRemnants change (§1).
- **Blocking on:** nothing.
- **Running:** nothing.

---

## Log

### 2026-12-19
- 09:40 Read the study logbook (12-19 entries), `261219-loss-trajectories`, `261219-gn-convergence` (setup, A/B/C
  definitions; G3's endpoint has an indefinite exact Hessian), knowledge NP note §21–22,
  `rabbit_minimizer_tolerances.md` options. Code read: `bench-wrem-gn/.../np_damping_wall.py` (rows, `_softplus_union`,
  `NPDampingWall` refusal from Arne's 193d762b6, "Address WRemnants softplus review feedback"),
  `params.py` (REPARAM: NP λ "unit" maps, width 0.5 / 0.1, no priors), `bench-rabbit-gn/rabbit/parsing.py` (trust-constr
  options: `--minimizerInitialBarrier`, `--minimizerInitialBarrierTol`, `--minimizerBarrierTol`, `--minimizerXtol`,
  `--minimizerInitialTrRadius`, `--minimizerWarmStart`, `--minimizerParamModelCurvature approximate` = GN).
- 09:50 Quantified how close the E1 minimum is to each row in σ units (E1 post-fit cov × row Jacobian):
  `scripts/slack_in_sigma.py` → `slack_in_sigma.txt`. Barrier-stage timeline from the E0/E1/G3 logs (inline
  parser, numbers in Result §0).
- 09:56 B1 (GN, μ0 = 1e-3) at it 136, loss 367.32 (+0.18), μ still 1e-3; CE (exact, no constraints, trust-krylov)
  at it 26, loss 2597. Neither is conclusive yet; they are not used in this note.

---

## Result

**What kind of evidence this is.** It is a design argument from the code and from the logs and covariance of the
existing L8 fits (E0, E1, G3 of `261218-timed-fits`; real data, blinded α_s, MPH stack, `--constraints --lattice`,
λ4_ν frozen). No new fit was run. The σ-unit slacks are linearised (E1 post-fit covariance × row gradient). The
mechanism claims in §0 are hypotheses that tests CE/CG of `261219-gn-convergence` can decide (§6).

### 0. What the constraint costs today, and where the minimum sits

Physical λ at the E1 minimum (θ → λ = anchor + width·θ): λ4 = 0.0045 GeV⁴, δλ2 = 0.074 GeV², λ2 = −0.257 GeV²
(so L2(0) = softplus-smoothed λ2 = 5e-8, i.e. switched off at Y = 0), λ2_ν = 0.093 GeV². All multipliers are ≤ 1e-4,
so no face is active.

| row | value at min | σ of the row (post-fit) | slack / σ | Δloss to reach the face (½z²) |
|---|---|---|---|---|
| λ2_ν ≥ 0 | 0.0935 GeV² | 0.0163 | 5.75 | 16.5 |
| 3λ∞²λ4 + L2(0)³ ≥ 0 (cubic) | 0.0135 GeV⁶ | 0.081 | **0.17** | 0.014 |
| b ≥ 0 OR λ4 ≥ 0 (union) | 7.39 | (δλ2 at 0.64σ; corner δλ2 = λ4 = 0 at 0.65σ, profiled) | — | ~0.2 to the corner |

Takeaway: the minimum is interior, but only 0.17σ inside the cubic row. Because L2(0) ≈ 0, that row is effectively
λ4 ≥ 0 here, and the union row adds nothing new at this point. The union's corner lies within 1σ, so profile scans
and toys will reach it even though the fit point does not.

The **one-row barrier bias** is the loss excess of the barrier optimum: u = z/2 + √(z²/4 + μ) in σ units, giving
Δloss = ½(u − z)². For μ = 0.1 / 0.02 / 4e-3 / 8e-4 it is 0.030 / 3.3e-3 / 2.3e-4 / 1.1e-5. Compare the barrier
stages read from the logs:

| fit | μ = 0.1 → 0.02 | 0.02 → 4e-3 | 4e-3 → 8e-4 | 8e-4 → 1.6e-4 | end |
|---|---|---|---|---|---|
| E1 (exact) | 0.72 h, +0.088 | 0.86 h, +0.065 | 1.47 h, +0.023 | **3.46 h**, +2.5e-5 | 3.85 h, +1.8e-6 |
| E0 (exact) | 2.54 h, +0.097 | 4.50 h, +0.024 | **11.39 h**, +5.5e-4 | 12.13 h | 13.3 h |
| G3 (GN) | 0.32 h, +0.091 | 0.48 h, +0.067 | never | — | 0.80 h (600 it), +0.053 |

(The numbers are when μ changed: wall time, then loss − 367.13772.) Takeaway: the plateau is not the barrier's
bias. In E1 the 2-hour stage runs at μ = 8e-4, where the bias is 1e-5, yet the loss has 0.02 left to fall. The
plateau is the barrier sub-problem converging slowly, through many rejected steps with the trust radius at 0.15-1.5.

The most plausible mechanism is interior-point slack scaling. scipy's trust-constr measures the slack step as
Δc/c. When a row sits at z = 0.17σ, a 1σ move of λ4 costs Δc/c ≈ 6 trust-radius units. So every direction with a
λ4 component (λ4 is −0.40 correlated with λ2_ν) is throttled to ~0.17σ per accepted step.

That trust-constr cannot finish fast near a weakly interior row is a property of the method. Barrier tuning can only
shorten the early stages. For GN the bias at μ = 4e-3 (2e-4) also cannot explain +0.053: G3 is simply not converging
its sub-problem, and its endpoint has an indefinite exact Hessian. Whether that comes from GN itself (a large
real-data residual, so the curvature term GN drops matters) or from the barrier is what test CG decides.

### 1. All rows as C² walls + trust-krylov (`NPDampingWall`, `-r`)

- **The union row is already C² as a penalty, if it gets a scale.** Take g = b′ + q′ + √(b′² + q′²) (b′ = δλ2/(s·q),
  q′ = λ4/0.5). g is analytic away from the origin, homogeneous of degree 1, ≥ 0 exactly on the union, with nonzero
  gradient on both boundary rays. The C² ramp is P(x) = x³/(3d) for 0 < x < d. So near the corner, P(−g) is
  homogeneous of degree 3 and C² on the unit circle. Its second derivatives are homogeneous of degree 1, so they go
  to 0 at the origin. P(−g) is therefore C² everywhere, including the corner (only the 3rd derivative jumps).
  Today the row is built without `scale=`, so the wall would use relu²(−g). That is degree 2 at the corner, with a
  direction-dependent Hessian and a curvature jump at the face, which is exactly the §21 limit-cycle shape. Arne's
  corner objection is right for relu² and for the hard row (the Jacobian direction there depends on the approach
  direction). It does not hold for the C² ramp.
- **The region is not reshaped.** The penalty is exactly zero on the whole union, so no physical point is excluded
  and the allowed region does not grow. A smooth max (softmax_τ, p-norm, softplus of max) is not needed. Each such
  form either admits unphysical points (softmax ≥ max: both slightly negative, up to τ ln2 on the diagonal) or
  excludes physical ones (an inner smoothing: the corner rounded off by ~ε). The product form P(−b′)·P(−q′) is also
  exact and C², but it is fourth order at the corner, so the wall is very soft there. All three are worse than the
  existing g. Can the fit reach the corner? The cold start sits on b = 0 (δλ2 anchor 0, λ4 = 0.4), and λ4 has to fall
  from 0.4 to 0.0045 while δλ2 rises to 0.074, so the path can pass close to it. That is why C² at the corner, not
  just "unreachable", is the argument that matters.
- **Speed.** There is no barrier, so no plateau and no slack scaling. In the interior the objective is identical, so
  the walled minimum equals the hard-constrained minimum exactly (to minimiser tolerance), not to ~μ. The §21 C²
  ramp removed the trust-krylov face limit cycle, and old walled trust-krylov fits reached the same minima as the
  trust-constr fits (§22). GN compatibility: yes. `approximate` curvature only touches the param model's term, so the
  wall's Hessian stays exact, and the fast GN runs in `ad-fit-speed` used exactly this setup.
- **Risks.** (i) Leaks: a C² face leaks ≤ g/(2k) + d/2, 7.6e-4 of the exponent at b_max in §21. That is irrelevant
  here because no face is active. (ii) Basin: walls keep the path physical, as in all pre-10-15 fits. An unwalled fit
  can still go to the unphysical basin (`np_wall_local_minima`), so test C (no wall) is a speed reference, not a
  candidate. (iii) If a future configuration ends on a face, the face-held covariance comes from
  `active_wall_face_sensitivity.md` (μ = k·P′) instead of trust-constr's multipliers. Small differences, documented.
- **Code (WRemnants only).** Give the union `Condition` a `scale`; λ4-side equivalence gives s ≈ 2b_max⁴/2 ≈ 2.5e4
  per unit g, so d ≈ 4e-8. Lift the `NPDampingWall` refusal for `tanh_2_softplus` (keep it for relu² / no-scale rows).
  Add tests: corner value, gradient and HVP continuity, by finite differences on a circle shrinking to the origin, in
  `test_np_damping_wall_c2.py`. Estimate ~10 lines + tests, half a day.
- **Decisions.** Luca and Arne: accept the penalty form for the softplus model (the #807 refusal was Arne's), and the
  union-row scale. Luca: whether the nominal returns to walls + trust-krylov, after 2 months of trust-constr nominal
  fits (since 10-15, §22).

### 2. Reparametrisation that removes a row

- **Cubic → λ4 = −L2(0)³/(3λ∞²) + h(φ)** with h = e^φ, φ² or softplus. Today the minimum sits 0.17σ (Δloss 0.014)
  from the face, and that is the worst case for every h:
  - **exp:** the face is at φ → −∞, with a shelf only 0.014 high, and σ_φ ≈ σ(λ4)/λ4 ≈ 6. The likelihood is very
    non-quadratic in φ, and a face-active configuration never converges (the "notch", §21).
  - **square:** mirror minima ±φ with a saddle at φ = 0 (the same pathology as the profiled κ_F in `params.py`), and
    a singular Jacobian on the face.
  - **softplus:** both of these, mildly.
- **Union → no smooth bijection exists** onto a ¾-plane (a non-convex union) without a singular point at the corner
  (z^{3/2}-type maps). It only moves the corner problem into the Jacobian.
- **Other consequences.**
  - Priors: none (NP λ are free), but the lattice CS term and every seed and warm start (`--seedFrom`, old
    fitresults) live in today's θ, so they would need conversion.
  - Cache validity is helped: only physical λ are ever evaluated.
  - Interpretation: λ4 becomes a derived quantity coupled to λ2, so `fitresult_lambdas.py`, the NP-function plots and
    the impacts per λ need the inverse map. σ(α_s) and the grouped NP impact are unchanged at an interior minimum
    (invariant under a nonsingular reparametrisation).
  - Code: a cross-parameter map in `params.REPARAM` / `scetlib_full_vector_tf` (today it is per-parameter only):
    1–2 days (the §21 "bound basis with squares" estimate).
- **Verdict:** not recommended. It is the worst option exactly when a row is near-active but not active, which is
  where we are.

### 3. Keep trust-constr, tune it (all options already exist in rabbit; no code)

- `--minimizerInitialBarrier 1e-3` (bias 1.7e-5) or 1e-4 (2e-7) removes the three early stages (μ 0.1 → 8e-4), up to
  1.5 h of E1. It cannot remove the slow final sub-problem, which is the plateau itself. A smaller μ even lets the
  slack shrink toward z, so the throttling stays. Cold, a small μ0 weakens the barrier's protection far from the
  region. That is harmless here: E1/E0 never touched a row.
- `--minimizerWarmStart on` (centred barrier on the start's central path) plus `--minimizerInitialBarrierTol` is the
  right polish for a start that is already near the minimum (option 4).
- `--minimizerXtol 1e-10 --minimizerBarrierTol 1e-9` are already in use; without them the fit stalls at ~μ.
- **Active-set "drop far rows":** dropping λ2_ν (5.75σ) and the union is safe to the extent that they never bind, but
  it gains nothing. Their barrier terms μ/c are negligible, and the throttling comes from the near row (the cubic),
  which cannot be dropped a priori. A real active-set method is not in rabbit (3–5 days, §21).
- **GN:** with an inexact Hessian a barrier sub-problem converges linearly at best. Tuning does not fix G3's
  indefinite-curvature region. Test B tells us how much μ0 alone buys. Expect it to help the early stages and not the
  end: B1 at 1129 s is +0.18 with μ still 1e-3.

### 4. Hybrid: walled (or unconstrained) trust-krylov, then the check or a short polish

- **The polish is only needed if a face is active.** If the trust-krylov endpoint satisfies every row strictly (the
  C² penalty and all its derivatives are exactly 0 there), it is a KKT point of the hard problem with zero
  multipliers. rabbit's post-fit (no active face = plain Hessian, PD check) then certifies it, and a constrained
  re-minimisation would not move it.
- **Recipe.**
  1. GN trust-krylov with C² walls.
  2. A short exact-curvature tail (test A logic: GN's fixed point is a true stationary point only once converged,
     and G3 / `ad-fit-speed` show GN can stop in non-minima or other true minima).
  3. Check rows ≥ 0 and the Hessian is PD.
  4. Only if a row is active: trust-constr warm (`--minimizerWarmStart on`, `--minimizerInitialBarrier` ~1e-5), with
     a few iterations expected.
  
  Without walls in step 1 (test C) the same recipe works when the endpoint is feasible, but it gives no protection
  against the unphysical basin. An infeasible endpoint then needs a cold constrained fit, not a polish.
- **Code:** none beyond §1. A tiny wrapper step in `fitterAD.sh` (feasibility check, polish conditional on an active
  face).
- **Decision (Luca):** whether a nominal minimum certified as "walled trust-krylov + KKT check" is acceptable in
  place of "trust-constr converged".

### 5. Comparison

| option | barrier plateau | GN-compatible | basin risk | face behaviour | code | decisions |
|---|---|---|---|---|---|---|
| 1 C² walls + trust-krylov | gone (no barrier) | yes (wall Hessian exact) | as old walled fits | leak ≤ d/2; face cov via k·P′ | WRemnants ~10 lines + tests | Luca + Arne: lift #807 refusal, union scale |
| 2 reparametrisation | gone for the removed row | yes | none (only physical λ) | exp: face unreachable; square: mirror minima | 1–2 days, seeds/tools re-mapped | Luca + Arne: new parameter meaning |
| 3 tune trust-constr | shortened, not removed | stalls stay (inexact sub-problems) | none | exact | none | none |
| 4 hybrid (1 + tail + check) | gone | yes, exact tail | as 1 | exact (polish only if active) | as 1 + wrapper | Luca: certification rule |

### 6. Recommendation and the tests that decide it

Recommendation: **option 4 built on option 1** for nominal and benchmark fits. Use option 3's
`--minimizerInitialBarrier 1e-4 --minimizerWarmStart on` only for the trust-constr polish when a face is active, and
in the meantime for any trust-constr fit we must keep. Do not reparametrise.

What `261219-gn-convergence` should show if this is right:

- **CE** (exact, no constraints, trust-krylov) reaches 367.13772 with every row strictly feasible, with no plateau,
  in clearly less minimisation time than E1 (3.9 h). That would confirm the plateau is the interior-point machinery
  and not the objective, and that the unconstrained minimum is the constrained one. If CE also crawls near +0.02, the
  plateau is the likelihood's own (curved λ2–δλ2 valley, corr −0.997) and option 1 helps less than predicted.
- **CG** (GN, no constraints) converging to the same point (or within reach of a short exact tail) would show GN's
  failure is the barrier. If it stalls near +0.05 with an indefinite exact Hessian like G3, GN needs the exact tail
  (test A) whatever the constraints are.
- **B1/B2** (GN, μ0 = 1e-3/1e-4): an improvement only in the early stages, with the final sub-problem still slow.
  That would confirm tuning does not remove the cost.
- **A** (exact warm from G3) shows how long an exact tail takes from a GN endpoint, which is the step-2 cost of the
  hybrid.

Not tested by any of these: the walled run itself (it needs the §1 code change). After the change, one walled
trust-krylov GN + tail run under the HARD RULE closes the question.

**Physics read.** The physicality region does not bind this fit. The minimum is an interior point with every
multiplier ≲ 1e-4, so how the region is imposed must not change the answer, and a method whose cost depends on it is
paying for nothing. That holds as long as the walled minimum is checked to coincide with E0/E1 (Δloss ≲ 1e-4, the
study's criterion). Two physics facts the method must still respect:

- L2(0) ≈ 0: the TMD small-b turn-on switches off at Y = 0 and only turns on for |Y| ≳ 1.9 (λ2 = −0.26, δλ2 = 0.074).
  This is allowed by the softplus form. Its near-flat λ2 direction (corr(λ2, δλ2) = −0.997) is the likeliest source
  of the curved valley and of GN's indefinite region.
- The union corner is within 1σ, so profile scans and toys need the union handled smoothly even though the fit point
  does not.

---

## Findings

1. The E1 minimum is interior. Row slacks in post-fit σ: λ2_ν 5.75, cubic 0.17 (≡ λ4 ≥ 0, since L2(0) = 5e-8),
   union corner 0.65 (profiled). (evidence: `slack_in_sigma.txt`, `scripts/slack_in_sigma.py`)
2. The barrier plateau is not the barrier's bias. E1 spends 2 h in the μ = 8e-4 stage (bias 1e-5) with 0.02 of loss
   left to fall, and E0 spends 7 h at μ = 4e-3. It is slow sub-problem convergence near a weakly interior row (likely
   interior-point slack scaling). (evidence: Result §0 table, from the E0/E1/G3 logs in
   `/ceph/.../261218_timed_fits/<V>/fit_<V>_*.log`)
3. As a C² penalty the softplus union row is C² at its corner (degree-3 homogeneity of P(−g)). The #807 refusal holds
   only because the row has no `scale` and would therefore use relu². This is general: worth a line in
   `knowledge/…/np_parametrization_constraints.md` §21 if Luca and Arne agree. (evidence: Result §1;
   `np_damping_wall.py` `damping_conditions`, union `Condition` built without `scale=`)
4. Reparametrising a row away is worst when the minimum is near-active but interior: a 0.014-high shelf (exp) or
   mirror minima (square). (evidence: Result §2)

---

## Open questions

- Is the trust-constr plateau slack scaling (my hypothesis) or the objective's own curved λ2–δλ2 valley? CE decides.
- L2(0) ≈ 0 at the minimum (TMD small-b turn-on off at Y = 0, on above |Y| ≈ 1.9): is that the intended physics of
  the softplus model on real data, or a sign that the λ2 direction is unconstrained? Not chased (Arne/Luca).
- Profile scans and toys will sample the union corner (0.65σ away). Under the hard row that is the C⁰ Jacobian
  point. Relevant for the LAT α_s scan still open in §22.
