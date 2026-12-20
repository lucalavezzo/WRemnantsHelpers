# SCETlib-AD heavy-quark nuisances: what one unit of θ means (OPEN)

Measured 2026-12-17 in `studies/ad-stack-benchmark/261217-cache-qualify/` (Result §5, Finding 3), on the Stage 24
HQ card (Arne's massive-b/c resummation with windows + matching scales; 65 AD parameters: 8 HQ TNPs, `hq_blend`,
`hq_blend_c`, `hq_mum_b`, `hq_mum_c`), SCETlib autodiff-sigmaul afaf4b08 + !40/!41/!42/!44, image v69.

## A runcard factor f acts like AD θ = 2·log2 f, not log2 f

The documented convention (Arne's: value = base·2^θ; the kernel comment "scale μ_m by 2^θ") says θ = 1 is a factor 2.
A native runcard change (`bottom/charm_mass_mum_factor`, explicit `*_blend_lo/hi`) by f, evaluated live, instead
matches the AD coordinate at **θ = 2·log2 f**:

| coordinate | native FD slope / AD slope (5 bins) | native f = 2 vs AD θ = 2 |
|---|---|---|
| hq_mum_b | 1.96-2.00 | identical to 4 digits |
| hq_mum_c | 1.98-1.99 | identical |
| hq_blend | 2.01-2.03 | identical |

(`hq_blend_c` was not probed; presumably the same.) The NaN edge agrees too: native `charm_mass_mum_factor = 0.5`
is NaN, as AD `hq_mum_c = −2` is (on 4 of 5 bins); AD `hq_mum_c = −1` is finite.

**Consequence if the AD side is the intended one:** a unit N(0,1) prior on `hq_blend*` / `hq_mum_*` is a factor
**√2** window / matching-scale variation, not 2. **Not determined which side is wrong:** the kernel
(`ad_kernel.hpp` ~1431, 1637-1649, 2981) and `ad_context.cpp` 483-485 apply the factor once, and the AD central
(θ = 0) does not move under the native change, so the doubling is outside the tape (per-node fill?) or in the native
path. Needs a non-AD reference and a check on Arne's tree (bbe517f). Open with Luca / Arne / SCETlib as of
2026-12-19. It does not affect cache correctness (cache = live AD to roundoff), only how the priors are read.

Evidence: `261217-cache-qualify/verify/native_fd_hq.json`, `verify/ad_theta_scan.npz`, `logs/ad_theta_m2.log`,
scripts `scripts/ad_theta_scan.py`, `scripts/ad_theta_m2.py`, `scripts/probe_central.py`.

## Related facts from the same study

- `hq_blend` / `hq_blend_c` are NOT inert at θ = 0 on this cache (Jacobian columns 7.3e-5 / 2.3e-6 of max, nonzero
  on their qT windows), so the inert-parameter check passes; of 65, only `tnp_b_qqDS` is exactly zero (frozen on main)
  (`261216-chain-prep` Finding 1).
- Evaluating the 536 MB HQ cache peaks at ~190-199 GB RSS at 24-32 threads (67 GB at 2): memory scales with threads
  (`261217-cache-qualify` Finding 5).
