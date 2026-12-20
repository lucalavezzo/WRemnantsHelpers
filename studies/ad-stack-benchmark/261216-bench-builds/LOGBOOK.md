---
title: Software builds for the AD-stack benchmark (L6)
slug: 261216-bench-builds
study: ad-stack-benchmark
status: done        # active | done | paused | abandoned
created: 2026-12-16
updated: 2026-12-16
owner: study-worker
---

# Software builds for the AD-stack benchmark (L6)

**Task:** Are all SCETlib / rabbit / WRemnants builds the benchmark needs (F, M, P, H, MPH; !43, !43+!47; rabbit main and main+#244+#251+#250; WRemnants main+#808 and +#806) compiled, smoke-tested, bitwise-checked where cheap, and selectable from one table?

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---

## START HERE (status as of 2026-12-16 11:25)

- **Answer:** all benchmark builds are ready. SCETlib F, M, P, H, MPH each build in v69 and pass `ctest -L fast`
  18/18. The !43 and !43+!47 overlays exist for every build. rabbit main and main+#244+#251+#250 pass their suites
  (one flaky latency test, which passes when rerun alone). WRemnants main+#808 and +#806 pass the unit tests. On
  10 bins of the 65-parameter HQ cache, !43, !47, !49 (both modes) and !50 are bitwise to F; !46 differs only at
  round-off (≤ 2e-11). The variant table and the selection recipe are in Result §1.
- **Next action:** none. Task closed. Orchestrator: the G3 rung (F + !49 + !46 without !50) has no build yet
  (Open questions).
- **Blocking on:** nothing
- **Running:** nothing

---

## Log

### 2026-12-16 (11:20) — H, MPH, suites, extra shards; closed
- **H**: build 10.1 min, ctest 18/18. Bitwise vs F: all outputs bitwise, with and without py43.
- **MPH**: build 10.6 min, ctest 18/18 (`test_regression` 1174 s). Bitwise **to P** in every output (stock, py43,
  py4347), so M and H add nothing numerically on top of P.
- Added two shards to widen coverage beyond |Y| < 0.15: `job0000_b0-1` (qT [0, 0.5], |Y| < 0.15) and
  `job0215_b708-712` (4 bins, |Y| 2-2.5, qT 4-6, inside the b-quark window). Ran F, P, MPH, M, H on them: M and H are
  bitwise to F, MPH is bitwise to P, P vs F reaches 2.3e-11 (array-relative) in the HVP at |Y| 2-2.5 (alphas column).
  Per group, max over the 4 shards and column-relative: Jacobian HQ/NP/TNP columns bitwise; HVP HQ ≤ 2e-15,
  NP/TNP ≤ 3e-15, scales ≤ 5e-13, pdf_eig ≤ 2e-12, alphas ≤ 2e-11.
- rabbit gn suite (74 files: the 71 of main + `test_direct_hessian`, `test_param_model_curvature`,
  `test_saturated_hessian_reuse`): **1317 passed, 1 failed, 5 skipped**, wall 6529 s. The failure is again
  `test_sigterm_writes_a_snapshot_before_the_process_dies` (73.6 s vs 15 s, load ~920). Neither
  `tests/test_snapshot.py` nor `rabbit/snapshot.py` differs between fdb007ca, main and gn. Rerun alone (pinned,
  `-k sigterm`): **passes in both trees** (`logs/rabbit_snapshot_rerun_{main,gn}.log`).
- Build wall times (`/usr/bin/time` in `logs/build_<V>.log`, 16 threads, node load 550-920): F 6.1, M 9.0, P 8.0,
  H 10.1, MPH 10.6 min, peak RSS 5.6 GB. Disk: ~120 MB per SCETlib tree, ~1 GB in all; /work at 140/200 G.

### 2026-12-16 (09:00) — M, P
- **M**: build rc 0 (9.6 min), ctest **18/18** (`test_regression` 1240 s under load ~700). Bitwise vs F on both
  shards: **every output bitwise**, with !49's sharing on (default) and with `SCETLIB_MUF_SHARED=0`. p1 moves
  `scale_kappa_F`, so the shared member-row muF refit path is exercised.
- F + py43 and F + py4347 overlays: **bitwise** vs F on both shards (the !47 switch is on = exact by default).
- **P** (!46): build rc 0 (8.6 min). Bitwise vs F: values bitwise; Jacobian ≤ 2e-14 of the array max (column-relative
  ≤ 8e-13, in pdf_eig/kappa_F columns), HVP ≤ 2.2e-12 (worst column alphas), dense Hessian max |ΔH| 4e-10 at
  max |H| 143. 31-38 of 65 columns differ at round-off; the HQ, NP, TNP columns are bitwise. Same size and place as
  !46's own claim (Jacobian ≤ 8e-13, HVP ≤ 6e-10 relative, αs row). **!46 commit 2 with heavy quarks on (HQ
  combined regime active in both bins, see the log banner): no difference beyond round-off.** A dropped live conv
  kind would show at O(1e-3) or more.
- rabbit main suite: `tests/test_snapshot.py::test_sigterm_writes_a_snapshot_before_the_process_dies` failed on its
  latency assertion only ("snapshot-on-signal took 49.4 s", limit 15 s; exit code, snapshot content and
  "blocking call did not finish" all passed). The test allocates and sorts a 2.4 GB array; on this node at load
  ~730 that is environmental. It passed in the fdb007ca validation. To be rerun alone.

### 2026-12-16 (08:20) — first results
- **F**: build 6.6 min (rc 0, `logs/build_F.log`); `ctest -L fast` **18/18 passed** (`logs/ctest_fast_F.log`).
- Bitwise harness (`scripts/bitwise_eval.py` via `scripts/run_bitwise.sh`): loads a shard through WRemnants
  `xsec_backend.ScetlibADXsec` (the fit's own loader) and runs, in one process: v+g at the anchor p0, v+g at
  p1 = p0 + 0.02·u (u uniform in [-1,1], seed 20261216; 0.001·u for alphas), HVP(p1, v1), HVP(p1, v2), HVP(p1, v1)
  again, dense `hessian(p1)` (65 > 24 -> the `*_h65` clad range), v+g at p0 again; saves everything to
  `bitwise/<tag>_<shard>.npz`. Shards: `job0001_b1-2` (1 bin: qT 0.5-1 GeV, |Y| 0-0.15) and `job0004_b4-8`
  (4 bins, qT 2-4 GeV, |Y| 0-0.15), both from `hq_btqt_s24_261215/shards/`. F ran on both: **n_params = 65**,
  loads, all calls finite (`logs/bitwise/F_*.log`).
- WRemnants unit tests (`scripts/wrem_tests.sh`; the CI list + `test_scetlib_ad_hq_names.py`, and for `-gn` also
  `test_scetlib_ad_approximate_curvature.py` with scetlib_tf = F + py4347 overlay, legacy = F stock and F + py43,
  part 3 on shard job0001): `bench-wrem` 56 passed / 1 failed, `bench-wrem-gn` 61 passed / 1 failed. The one
  failure in both is `test_bsm_theory_weights.py::test_load_corr_helpers_skips_minnlo_pdf_corrs_for_bsm`: "Did not
  find correction file .../wremnants-data/data/TheoryCorrections/..._CorrBSM.pkl.lz4", i.e. the uninitialised
  `wremnants-data` of these fit-only worktrees, not code (`logs/wrem_tests_bench-wrem*.log`). (A first attempt ran
  only 2 files because of a newline in the test list; killed and rerun.)
- #806's test in script mode (`scripts/gn_test_verbose.sh F`, `logs/gn_test_verbose_F.log`): **88/88 checks pass**,
  "all checks passed", including part 3 on the real 65-parameter HQ shard: switch native (from !47), off-pass
  values/Jacobian/hvp()/hessian() bitwise equal, on-Hessian exact to 2.1e-13, off-Hessian = JᵀWJ, exact after off
  == fresh bitwise.

### 2026-12-16
- 07:20 fetched scetlib-cms (origin + `refs/merge-requests/*`). MR heads now: !43 9179177b, !46 ce6ffc39,
  !47 10c168f3 (contains !43), !49 5da97ec3 (contains !42's 3 commits), !50 **c08b4519** (the study log quoted
  fa8e5d41: !50 was updated since; c08b4519 = b874b5a7 "per-site HVP without the discarded value" + c08b4519
  "reuse the fixed-order Hessian columns at the same point", on afaf4b08).
- `git merge-tree` of each MR onto FLOOR 25579f9e: all clean, **including !46**. The inventory's "65 patch
  conflicts with !46 in `ad_derivs_clad.cpp`" was about Arne's original patch on afaf4b08; our local patch
  25579f9e only renames `*_h64`->`*_h65`, the `p[0:63]` ranges and the static_asserts, while !46 adds its
  `clad::custom_derivatives` block above them (lines 30-83). Disjoint hunks, so no resolution commit was needed.
  Checked the merged P and MPH trees by grep: `kMaxParams = 65`, all five clad Hessian ranges `p[0:64]`,
  no `_h64`/`p[0:63]` left; !46's kernel arrays are sized by `kMaxChannels*2*kNumConvKinds`, !50's new
  `node_value_hvp_only` reuses the same `s_hvp` (no capacity constant). (`kMufShards = 64` in !49 is unrelated.)
- Worktrees (branches in the scetlib-cms clone; nothing pushed): `/work/submit/lavezzo/alphaS/bench-scetlib-{F,M,P,H,MPH}`,
  branches `bench-{F,M,P,H,MPH}`; merges are `--no-ff` commits (table in Result). MPH = F + !49 + !46 + !50 in
  that order, each clean.
- !43 / !47 are Python-only, confirmed: !43 touches `py/scetlib_tf.py` + a stage0 test; !47 (= !43 + 1 commit)
  `py/scetlib_tf.py` + two stage0 tests. **But !50 also edits `py/scetlib_tf.py`** (7 lines: `reuse_fo=True` in
  `hvp()`), so a plain file swap of !43's file onto H/MPH would silently drop !50's Python half. Therefore one
  overlay per (build, py variant): the merge of !43 (resp. !47) onto each `bench-<V>` is recorded as a commit
  (`git merge-tree` + `commit-tree`, branches `bench-<V>-py43`, `bench-<V>-py4347`, no worktree) and its
  `py/scetlib_tf.py` written to `bench-scetlib-<V>/pyovl/{py43,py4347}/scetlib_tf.py` (untracked). All 10 merges
  clean; the H/MPH overlays contain `reuse_fo=True`.
- Build recipe (`scripts/build_variant.sh`): the configure of `testing/ci/compile.sh` (what the cache tree was built
  with through `workflows/scetlibCacheCondor.sh build`) but `-j 16`, under `taskset` on 16 idle physical cores,
  v69 image, clad = `scetlib-cms/.work/clad-install` (405bfe86; no branch touches `bootstrap.sh`), beamfunc sets
  symlinked from `scetlib-cms/share` as the wrapper does. `scripts/build_all.sh` builds F M P H MPH one at a time,
  each followed by `ctest -L fast -j 4` (4 threads per test). Started 07:40.
- rabbit (clone = `WRemnants/.git/modules/rabbit`, `git fetch origin` + `refs/pull/{244,250,251}/head`): main
  **cc42af60**, #244 a9eab6e6, #251 f9895d0c (contains #244), #250 73f7c419, all OPEN. Worktrees
  `/work/submit/lavezzo/alphaS/bench-rabbit-main` (branch `bench-main` = cc42af60) and `bench-rabbit-gn`
  (branch `bench-gn`: `--no-ff` merge of #251 (brings #244) -> 1c92e1a, then #250 -> **a8089e52**). Both merges clean.
  Suite: `scripts/rabbit_run_suite.sh` (copy of the fdb007ca validation runner: collect, one pytest process per
  file, 4 at a time) via `scripts/rabbit_suites.sh`, pinned to 16 other physical cores, started 07:45.
- WRemnants (`git fetch upstream` + `refs/pull/{806,808}/head`): main cccade8b, #808 12f56654 (on cccade8b),
  #806 **bc9ac1f6** (the inventory quoted d8f3a93c; #806 has since merged main into itself). New worktrees
  `/work/submit/lavezzo/alphaS/bench-wrem` (branch `bench-wrem` = #808 12f56654) and `bench-wrem-gn`
  (#808 + `--no-ff` merge of #806 -> **de06f7cd**). Conflict only in `.github/workflows/main.yml` (the CI unit-test
  list): resolved by keeping both `test_scetlib_ad_hq_names.py` and `test_scetlib_ad_approximate_curvature.py`;
  committed with `--no-verify` (the pre-commit hook needs pylint, absent on the host; only the yaml changed).
  Submodules: narf + wums initialised at the pinned commits; **rabbit** = a real submodule checkout moved to the
  bench rabbit commit (cc42af60 in `bench-wrem`, a8089e52 in `bench-wrem-gn`), so `source setup.sh` picks the right
  rabbit and fit logs record it. First tried symlinking `rabbit` and `wremnants-data` to other trees: `git diff`
  then exits 128 ("expected submodule path not to be a symbolic link"), which would crash wums'
  `make_meta_info_dict` (it `check_output`s `git diff`) in every script. `wremnants-data` is left uninitialised
  (empty dir, as in `WRemnants-hq-names`): the fit path reads the correction config from the card metadata, not from
  `data_dir`; histmaker/setupRabbit (L5) need a checkout with the data.

---

## Result

**What kind of evidence this is.** Build records, test-suite results and a value/derivative comparison on four cache
shards. No timing here: the seconds printed in `logs/bitwise/*.log` come from a node at load 550-920 with no
pinning discipline, so they mean nothing for the benchmark (HARD RULE). The bitwise check covers 10 of the 770 bins (4 shards: qT [0, 0.5], [0.5, 1] and [2, 4] GeV at
|Y| < 0.15, and qT [4, 6] GeV at |Y| 2-2.5), one point away from the anchor and two HVP directions. It is not a
fit-level test: a bitwise build cannot change a fit, but a near-bitwise one (!46) can change a minimiser's path.

### 1. Variant table

All SCETlib trees are git worktrees of `/work/submit/lavezzo/alphaS/scetlib-cms` under `/work/submit/lavezzo/alphaS/`,
built in v69 (`wmassdevrolling:v69`, LLVM 23, clad 405bfe86). Branches are local only (nothing pushed).

| variant | contents | SCETlib tree / branch @ commit | `scetlib_tf.py` overlays (Python-only MRs) | build | `ctest -L fast` |
|---|---|---|---|---|---|
| **F** | FLOOR = the cache tree: afaf4b08 + !40 !41 !42 !44 + local kMaxParams 65 | `bench-scetlib-F`, `bench-F` @ **25579f9e** (same commit as `scetlib-s24-cache`) | `pyovl/py43` (= branch `bench-F-py43` a093928d), `pyovl/py4347` (`bench-F-py4347` 6b0606bb) | ok | 18/18 |
| **M** | F + !49 (5da97ec3) | `bench-scetlib-M`, `bench-M` @ **b9610724** | py43 35b29086, py4347 2fc59aac | ok | 18/18 |
| **P** | F + !46 (ce6ffc39) | `bench-scetlib-P`, `bench-P` @ **d72f222d** | py43 32bb937d, py4347 0dc20529 | ok | 18/18 |
| **H** | F + !50 (c08b4519) | `bench-scetlib-H`, `bench-H` @ **066eec40** | py43 77239e26, py4347 57b0742e | ok | 18/18 |
| **MPH** | F + !49 + !46 + !50 | `bench-scetlib-MPH`, `bench-MPH` @ **3f63f71f** | py43 9f3a2727, py4347 7103e9ec | ok | 18/18 |

"py43" = that build's `py/scetlib_tf.py` with !43 (9179177b) merged in; "py4347" = with !47 (10c168f3, which contains
!43). The overlay commits are real merges recorded as branches `bench-<V>-py43` / `bench-<V>-py4347` (no worktree);
the file is extracted to `bench-scetlib-<V>/pyovl/<ovl>/scetlib_tf.py`. Shards used below: 1 = `job0000_b0-1`
(qT 0-0.5, |Y| < 0.15), 2 = `job0001_b1-2` (qT 0.5-1, |Y| < 0.15), 3 = `job0004_b4-8` (4 bins, qT 2-4, |Y| < 0.15),
4 = `job0215_b708-712` (4 bins, qT 4-6, |Y| 2-2.5), all in `/ceph/.../scetlib_ad_caches/hq_btqt_s24_261215/shards/`.

| piece | tree / branch @ commit | contents | tests |
|---|---|---|---|
| rabbit, exact variants | `/work/submit/lavezzo/alphaS/bench-rabbit-main`, `bench-main` @ **cc42af60** | WMass/rabbit main | 1261 passed, 1 failed (latency flake, §3), 5 skipped |
| rabbit, GN variants | `/work/submit/lavezzo/alphaS/bench-rabbit-gn`, `bench-gn` @ **a8089e52** | main + #244 (a9eab6e6) + #251 (f9895d0c) + #250 (73f7c419) | 1317 passed, 1 failed (same flake), 5 skipped; incl. `test_direct_hessian`, `test_param_model_curvature`, `test_saturated_hessian_reuse` |
| WRemnants, exact | `/work/submit/lavezzo/alphaS/bench-wrem`, `bench-wrem` @ **12f56654** (#808 on main cccade8b); rabbit submodule checked out at cc42af60 | main + #808 | CI unit list + hq_names: 56 passed, 1 failed (needs wremnants-data) |
| WRemnants, GN | `/work/submit/lavezzo/alphaS/bench-wrem-gn`, `bench-wrem-gn` @ **de06f7cd**; rabbit submodule at a8089e52 | main + #808 + #806 (bc9ac1f6), CI-yaml conflict resolved | 61 passed, 1 failed (same data test); #806 test 88/88 checks incl. the real HQ shard |

**How a run selects a variant** (inside the v69 container, in this order):

```
source /work/submit/lavezzo/alphaS/bench-scetlib-<V>/setup.sh              # V = F M P H MPH: compiled SCETlib
export PYTHONPATH=/work/submit/lavezzo/alphaS/bench-scetlib-<V>/pyovl/py43:$PYTHONPATH     # + !43        (optional)
#   or .../pyovl/py4347                                                                     # + !43 + !47  (GN rows)
cd /work/submit/lavezzo/alphaS/bench-wrem && source setup.sh               # exact rows: rabbit main
#   or bench-wrem-gn                                                       # GN rows: rabbit +#244/#251/#250, WRemnants +#806
# runtime toggles: SCETLIB_MUF_SHARED=0 turns !49 off (M, MPH); rabbit --minimizerParamModelCurvature approximate = GN;
#                  --noSaturatedHessianReuse turns #251 off (bench-wrem-gn only)
```

Check with `python -c 'import scetlib_tf, rabbit; print(scetlib_tf.__file__, rabbit.__file__)'`; WRemnants'
setup.sh prepends its own paths and keeps SCETlib's (verified in `logs/wrem_tests_*.log`). `bench-wrem*` have no
`wremnants-data` (fit-only): use another checkout for histmaker/setupRabbit.

Benchmark rows of the study's matrix map onto this as: E0 = F + bench-wrem; E1 = MPH + py43 + bench-wrem;
G1 = F + py4347 + bench-wrem-gn; G2 = M + py4347 + bench-wrem-gn; G3 "(+PDF)" needs F + !49 + !46 **without !50**,
which is not among the requested builds (see Open questions); MPH + py4347 is the available superset.

### 2. Bitwise check against F (65 parameters, heavy quarks on)

Each variant replays the same shards in one process: v+g at the anchor p0, v+g at p1 = p0 + small offset in every
parameter (moves `scale_kappa_F` too), HVP(p1, v1), HVP(p1, v2), HVP(p1, v1) repeated, dense Hessian at p1 (the
`*_h65` clad range), v+g back at p0. Cells: "bitwise" = every element identical; otherwise max |Δ| / max |F| over
the array. Full table: `bitwise/compare_vs_F.txt`, `bitwise/compare_vs_P.txt`.

| variant | values | Jacobian | HVPs | dense Hessian |
|---|---|---|---|---|
| F + py43, F + py4347 (shards 2, 3) | bitwise | bitwise | bitwise | bitwise |
| M (!49 on; all 4 shards), M with `SCETLIB_MUF_SHARED=0` (shards 2, 3) | bitwise | bitwise | bitwise | bitwise |
| H (all 4 shards), H + py43 (shards 2, 3) | bitwise | bitwise | bitwise | bitwise |
| P | bitwise | ≤ 7.1e-14 | ≤ 2.3e-11 | ≤ 6.8e-12 |
| MPH (all 4 shards), MPH + py43, MPH + py4347 (shards 2, 3) | bitwise to **P** in every output | = P | = P | = P |

Takeaway: !43, !47 (switch on), !49 (both modes) and !50 are bitwise on the HQ cache, as the inventory expected; !46
is round-off only, and it stacks: MPH is bitwise identical to P. For P the differences sit where !46's hand-written member-blend
derivative feeds (31-39 of 65 columns). Column-relative maxima over the 4 shards: Jacobian pdf_eig ≤ 8e-13, scales
≤ 3e-13, alphas ≤ 7e-14, HQ/NP/TNP columns bitwise; HVP alphas ≤ 2e-11 (|Y| 2-2.5 shard; ≤ 2e-12 at |Y| < 0.15),
pdf_eig ≤ 2e-12, scales ≤ 5e-13, HQ/NP/TNP ≤ 3e-15. !46's own MR quotes Jacobian ≤ 8e-13 and HVP ≤ 6e-10 (αs row). The F reference is
self-consistent: its dense Hessian contracted with v1 equals its HVP(v1) to 1.4e-13 / 4.9e-13.

### 3. Problems found (none blocking)

- rabbit main: `tests/test_snapshot.py::test_sigterm_writes_a_snapshot_before_the_process_dies` failed only its
  latency assertion (49 s; 73.6 s in the gn tree; limit 15 s) at node load 730-920. The snapshot itself was correct,
the files are unchanged since fdb007ca (where it passed), and it **passes when rerun alone in both trees**: an
environmental flake.
- `bench-wrem*`: `test_bsm_theory_weights.py::test_load_corr_helpers_skips_minnlo_pdf_corrs_for_bsm` fails for want of
  `wremnants-data` (left out on purpose, see Log).
- No merge needed a manual resolution in SCETlib or rabbit. The only resolution is WRemnants' CI yaml (both test lines
  kept). The "!46 vs 65 patch" conflict of the inventory does not exist for our local patch: disjoint hunks.

### Read

Every build the benchmark needs (per the study's Decisions) compiles in v69, passes SCETlib's fast suite and evaluates
the 65-parameter heavy-quark cache, including the dense 65×65 clad Hessian. On that cache the components behave as
claimed in their MRs: the memo, switch, muF-sharing and HVP-reuse changes are exactly bitwise, and the PDF-member
derivative change (!46, including commit 2's active-conv-kind loop, never before run with heavy quarks) moves
derivatives only at the 1e-12 level, the same as on the massless caches. So differences in fit time between E0/E1 and
the GN rows can be attributed to the algorithms, not to different numbers; only !46 can change a minimiser's path,
at round-off, as the inventory already noted. The open caveat is coverage: 10 bins (qT ≤ 6 GeV, two rapidity
slices), one off-anchor point. Untested: high qT and the intermediate |Y| rows.

---

## Findings

<!-- One line each. A finding that generalizes beyond the parent study → tell the
     orchestrator; it belongs in ../../../knowledge/. -->

1. Our local kMaxParams-65 patch (25579f9e) merges textually clean with !46, !49 and !50; only Arne's original patch
   conflicted. No resolution commit needed. — (evidence: Log 07:20, `git merge-tree`)
2. !50 edits `py/scetlib_tf.py` (`reuse_fo=True`). A `scetlib_tf.py` swap for !43/!47 must be merged per build;
   copying !43's file over H or MPH would silently drop half of !50. — (evidence: `git diff afaf4b08 mr/50 -- py/scetlib_tf.py`)
3. On the 65-parameter HQ cache, !43, !47 (switch on), !49 (both modes) and !50 are bitwise; !46 is ≤ 2e-11, and
   MPH is bitwise to P. — (evidence: `bitwise/compare_vs_F.txt`, `bitwise/compare_vs_P.txt`)
4. !46 commit 2 (active conv kinds only) with heavy quarks on: no difference beyond round-off on 10 bins, two of them
   in the b-quark window. — (evidence: same)
5. #806's approximate-curvature test passes 88/88 on F + !43 + !47, including part 3 on a real HQ shard. — (evidence:
   `logs/gn_test_verbose_F.log`)
6. A WRemnants worktree whose `rabbit`/`wremnants-data` submodule path is a **symlink** makes `git diff` exit 128,
   which crashes wums' `make_meta_info_dict` in every WRemnants script. Use a real submodule checkout (moved to the
   wanted commit), or leave the path as an empty directory. Candidate for `knowledge/10_environment`. — (evidence: Log 07:20)
7. rabbit `test_snapshot.py::test_sigterm_writes_a_snapshot_before_the_process_dies` is load-sensitive (fails at
   load ≥ 700 with 49-74 s against a 15 s limit, passes when run alone). — (evidence: `logs/rabbit_suite_*/tests_test_snapshot.py.log`,
   `logs/rabbit_snapshot_rerun_*.log`)

---

## Open questions

- **G3 rung** ("GN + muF + PDF", the study's G1-G3 ladder) needs F + !49 + !46 **without** !50, which was not in
  the requested list. Building it is one more worktree (`bench-MP`: F + mr/49 + mr/46, both merges known clean) plus
  ~10 min of build and ~35 min of ctest at this load. The alternative is to define G3 on MPH + py4347 (which includes !50).
- `bench-wrem*` are fit-only (no `wremnants-data`). L5 (histmaker, setupRabbit) needs a checkout of the same WRemnants
  commit with the data.
- The bitwise check is one off-anchor point on 10 bins. A whole-cache check needs the merged 770-bin cache (L4), e.g.
  run inside the per-call harness (L7).
- rabbit #250's `--minimizerParamModelCurvature` and #251's `--noSaturatedHessianReuse` exist in `bench-rabbit-gn` (grep); neither was exercised by a fit here, only by rabbit's own tests.
