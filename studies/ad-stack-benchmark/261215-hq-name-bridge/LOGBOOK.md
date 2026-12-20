---
title: WRemnants HQ name bridge PR
slug: 261215-hq-name-bridge
study: ad-stack-benchmark
status: done
created: 2026-12-15
updated: 2026-12-15
owner: study-worker
---

# WRemnants HQ name bridge PR

**Task:** Can a minimal WRemnants PR to main (name bridge only: identity `hq_*` rabbit names, zero centrals, HQ impact groups) let heavy-quark SCETlib-AD caches through `params.rabbit_name` / `SCETlibADParamModel` / `cache_to_theorycorr.py`? (Ledger L1)

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---

## START HERE (status as of 2026-12-15)

- **Answer:** yes. Draft PR [WMass/WRemnants#808](https://github.com/WMass/WRemnants/pull/808) (branch
  `scetlib-ad-hq-names`, commit 12f56654 on main cccade8b) gives the 12 `hq_*` names identity rabbit names, central 0
  and HQ impact groups. `params.rabbit_name` no longer raises on an HQ registry. Name bridge only.
- **Next action:** CI watch (state at close in ## Log); review, then ready-for-review is Luca's call.
- **Blocking on:** nothing.
- **Running:** nothing.

---

## Log

### 2026-12-15
- Sources read: Arne's `stage14_from_upstream_wremnants.patch` (the `params.py` hunk: 10 names incl. `hq_mum_*`,
  `hq_blend*`, no cusp), `stage22_wremnants.patch` (swaps to the 8 TNPs incl. `hq_tnp_cusp_*`, drops windows + mum),
  and Stage 23 `helpers/registry.py` (monkeypatches windows + mum back, groups `scetlibHQwindows`,
  `scetlibHQmatchingScales`). Union = 12 names.
- Checked against SCETlib `origin/autodiff-sigmaul` afaf4b08, `src/qT/ad/ad_context.cpp:303-335`: registers exactly
  `hq_mum_b/c` (mum option), `hq_tnp_{cs,cusp,beam}_{b,c}`, `hq_tnp_primary2_{b,c}` (fixed order >= NNLO),
  `hq_blend` / `hq_blend_c` (blend option + regime), and a 13th, `hq_tnp_ic` (intrinsic charm only), left out per scope.
  `_c` names only with a massive charm. All registered at 0 (mum/blend) or at `_cfg.hq.tnp_*`, which the runcard can
  set via `[Heavy_quarks] bottom_mass_tnp_*` (default 0; `prod/scetlib_run/scetlib_run/config.py:224`).
- Main's prior rule (`params.prior_sigma`): anything outside `FREE_PARAMS` gets sigma = 1 → no code needed.
  `tape_served` stays False for `hq_*` (no runcard key, so `cache_to_theorycorr --npLambda` refusal is correct).
  Anchor path: `corr_anchor_key` None → `structural_central` 0 (param_model `_resolve_anchor`, cache_to_theorycorr
  `check_config_describes_point`).
- Worktree `/work/submit/lavezzo/alphaS/WRemnants-hq-names` off `upstream/main` cccade8b. Edited `params.py`
  (+33 lines: `HQ_*` name tuples, `EXPLICIT_NAMES.update`, `STRUCTURAL_CENTRAL`, 7 groups), new
  `scripts/tests/test_scetlib_ad_hq_names.py` (8 tests, cache-less stub model) + CI list. 8/8 pass in the container;
  `test_np_softplus.py`, `test_np_damping_wall_c2.py` still pass. Container black/isort/flake8 (CI flags) clean,
  committed inside the container. Pushed to WMass/WRemnants, draft PR #808.
- CI run 49664765189: `linting` job (lint + unit tests incl. the new test) completed **success** after handback;
  Hodor review skipped (draft). Downstream histmaker jobs not watched.

---

## Result

**What this is:** a code change, tested with a cache-less stub of `SCETlibADParamModel` (no HQ cache exists on
sigmaul yet, so nothing here has been run on a real HQ cache or in a fit).

The WRemnants `scetlib_ad` layer now knows the 12 heavy-quark AD coordinates SCETlib `autodiff-sigmaul` (afaf4b08)
registers for the Stage 24 configuration:

| group (impact label) | members | registered when |
|---|---|---|
| `scetlibHQcs` | `hq_tnp_cs_b`, `hq_tnp_cs_c` | `heavy_quark_nuisances = yes` (`_c`: massive charm) |
| `scetlibHQcusp` | `hq_tnp_cusp_b`, `hq_tnp_cusp_c` | same |
| `scetlibHQbeam` | `hq_tnp_beam_b`, `hq_tnp_beam_c` | same |
| `scetlibHQprimary2` | `hq_tnp_primary2_b`, `hq_tnp_primary2_c` | same, fixed order >= NNLO |
| `scetlibHQwindows` | `hq_blend`, `hq_blend_c` | `heavy_quark_blend_nuisances = yes`, combined regime |
| `scetlibHQmatchingScales` | `hq_mum_b`, `hq_mum_c` | `heavy_quark_mum_nuisances = yes` |
| `scetlibHQ` | all 12 | |

Each has rabbit name = SCETlib name, central 0 (structural), a N(0,1) prior (main's rule for names outside
`FREE_PARAMS`), no reparametrisation, and is not default-frozen (Stage 24 floats `hq_mum_*`; Stage 23 froze them via
`--freeze`). Takeaway: the hard blocker "KeyError on every `hq_*`" from
[repro-gap](../261215-repro-gap/LOGBOOK.md) §1 is removed; the six fine groups partition `scetlibHQ`.

**Physics read.** These are theory nuisances in units of their natural size (SCETlib doc
`heavy-quark-mass-effects.md`: TNPs as c in units of its natural size, `hq_mum` = mu_m x 2^theta, `hq_blend` the
window position), so unit Gaussian priors centred at 0 are the intended treatment, the same as for the massless
`resumTNP_*`. The bridge changes no prediction: it only lets these parameters be named, anchored, constrained and
grouped. It does not supply Arne's massless-reference normalisation (route A), so route B (self-normalised massive
correction) is what it enables.

---

## Findings

1. SCETlib afaf4b08 can register 13 `hq_*` names, not 12: `hq_tnp_ic` (intrinsic charm, only with a charm-fitting
   PDF) is also there and still has no rabbit name. Not needed for CT18Z. — (evidence: `ad_context.cpp:333-334`)
2. HQ TNP centrals come from `[Heavy_quarks] bottom_mass_tnp_*` in the runcard (default 0). The param model anchors them
   at 0 regardless; `cache_to_theorycorr` refuses a cache built with them nonzero. — (evidence: `scetlib_run/config.py:224`)
3. `_setup_priors` refuses priors-off only for `resumTNP_*` / QED steps; with `priors=0` the HQ TNPs would float free
   without a warning. — (evidence: `param_model.py:797-818`)

---

## Open questions

- `hq_tnp_ic` naming (Finding 1), if a charm-fitting PDF is ever used.
- Whether the priors-off guard should cover `hq_*` (Finding 3). Not fixed: out of scope.
- `_check_no_inert_params` refuses a fitted parameter with zero derivative at the start. `hq_blend` / `hq_blend_c`
  have one-sided responses in SCETlib's doc table (e.g. +0.00/+0.40 %); if the derivative at theta = 0 is exactly
  zero in some configuration, the model would refuse them. Untested (needs a real HQ cache, L4).
