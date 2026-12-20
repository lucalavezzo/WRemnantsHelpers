# Benchmark evidence for the open SCETlib MRs and WRemnants PRs (ad-stack-benchmark, 2026-12-19)

Setup common to all numbers below:
- **Cache:** `hq_btqt_s24_261215`, 770 bins, 65 AD parameters. Massive b/c `bT_qT`, N3LL+NNLO, softplus NP, QED off.
  Qualified against live SCETlib (`studies/ad-stack-benchmark/261217-cache-qualify`).
- **Card:** real reco Z ptll×yll card. `SCETlibADParamModel` with hard softplus constraints and the lattice CS term.
- **Base:** SCETlib autodiff-sigmaul afaf4b08 + !40/!41/!42/!44 + a local kMaxParams=65 patch (= build "F"). rabbit main
  cc42af60. WRemnants main + #808.
- **Timing:** per call, one process at a time on 128 pinned physical cores of NUMA node 0 (THP off), median of
  repeats. CPU-s is the primary metric; ratios are ±10 % (F drifted 16 % overnight at constant instruction counts).
  Details: `studies/ad-stack-benchmark/261217-percall-timings/LOGBOOK.md` and `table_seq.md`.
- **Agreement:** each variant vs F on the saved loss, gradient, HVP and Hessian.

Absolute F costs: value+gradient ~1600 CPU-s (12.5 s wall); one HVP ~3200 CPU-s (25 s); post-fit dense Hessian
182k CPU-s (24 min); peak RSS 192 GB.

## scetlib-cms !46 (member-block-custom-derivative, PDF-member blend off the clad tape)
- CPU-s / F: value+gradient 0.23, HVP 0.26, dense Hessian 0.27. Peak RSS unchanged (191 GB).
- Agreement: round-off only, ≤ 1.7e-13 relative (loss bitwise; gradient 7.3e-14; HVP 1.7e-13; Hessian 4.6e-14).
  First test with heavy quarks on (commit 2 had never run with HQ): `261216-bench-builds` also found Jacobian ≤ 8e-13
  and HVP ≤ 2.3e-11, with the HQ/NP/TNP columns bitwise or ≤ 3e-15, on 10 bins incl. two inside the b window.
- Merges cleanly with the local kMaxParams=65 change and with !49/!50.

## scetlib-cms !49 (muf-shared-fits-on42, on !42)
- Peak RSS 192 → 56 GB. CPU-s / F ~0.94 (value+gradient), ~0.88 (HVP), 0.94 (dense Hessian): mostly a memory change.
- Agreement: bitwise (also with `SCETLIB_MUF_SHARED=0`).

## scetlib-cms !50 (hvp-fo-memo: drop the discarded primal, reuse fixed-order Hessian columns)
- Alone on F: ~4.6 % fewer instructions per HVP; CPU-s within noise (0.96-1.03).
- On top of !46 (MPH vs P): HVP 806 vs 876 CPU-s (-8 %), dense Hessian 45.4k vs 49.0k CPU-s (-7 %), instructions per
  HVP -16 %.
- Agreement: bitwise.

## scetlib-cms !43 (hvp-memo-per-point) and !47 (second-order-switch)
- !43: no per-call cost change, but fewer calls. In a scripted stock-minimiser + 3× post-fit sequence, F executes 198
  of 201 requested HVPs, with !43 only 80. Post-fit dense Hessians 2 and 3 take 1.2 s instead of ~1450 s. Bitwise.
- !47 (with rabbit #250/#251 and WRemnants #806, Gauss-Newton): an HVP inside the minimiser costs milliseconds (no
  SCETlib second-order call). Loss and gradient are bitwise. With trust-constr + hard constraints, GN ALONE does not
  converge (stalls 0.02-0.06 above the minimum in the curved TMD valley; the post-fit then refuses a non-minimum). As a
  FIRST LEG it pays: GN capped at 150 iterations, then a warm exact trust-constr leg with full spectral
  preconditioning, reaches the exact minimum in 2724 s / 0.340M CPU-s minimisation vs 13875 s / 1.757M for the cold
  exact fit (5.2×; the preconditioner alone gives 2.8×, GN 1.8× on top), timed under the study's rule
  (`261219-recipe-retime`). (Updated 2026-12-20.)

## Full stack (MPH + !43, exact) vs baseline, full cold fit (wall, shared node)
- E1 (MPH + !43): minimisation 3.85 h (151 it), covariance 6.2 min, impacts seconds, whole fit 4.0 h / 1.81M CPU-s, peak RSS 67 GB.
- E0 (F): minimisation 13.87 h (112 it), post-fit ~90 min, whole fit 15.4 h / 7.06M CPU-s, peak RSS 197 GB.
- (Corrected 2026-12-20; an earlier version had E0 12.9 h / 107 it and E1 71 GB, read before the fits finished.)
- Same minimum (loss 367.13772).

## WRemnants #808 (HQ name bridge)
- Used for the whole chain (`cache_to_theorycorr.py`, histmaker, card, model build, five full fits) on the 65-parameter
  HQ cache. `hq_blend`/`hq_blend_c` pass the inert-parameter check (Jacobian columns 7.3e-5 / 2.3e-6 of max).
- CI green; hodor "Patch is correct" after a60ae3ab; cmsmwbot ✅ merge.
