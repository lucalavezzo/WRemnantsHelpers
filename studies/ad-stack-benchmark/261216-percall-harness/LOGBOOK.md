---
title: Per-call benchmark harness (L7, harness part)
slug: 261216-percall-harness
study: ad-stack-benchmark
status: done          # active | done | paused | abandoned
created: 2026-12-16
updated: 2026-12-16
owner: study-worker
---

# Per-call benchmark harness (L7, harness part)

**Task:** can we time, per call and under the timing HARD RULE, exactly the SCETlib-AD calls a rabbit fit makes (loss+grad, one HVP, the post-fit dense Hessian, peak RSS) and count the HVPs executed vs requested over a stock-minimiser-like call sequence (for !43), for any build variant given only as paths, and is the harness debugged on a small cache and ready for the 770-bin `hq_btqt_s24_261215`?

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---

## START HERE (status as of 2026-12-16 08:45)

- **Answer:** yes. `scripts/run_bench.sh` + `scripts/percall_bench.py` builds the real rabbit Fitter with
  `SCETlibADParamModel` and times the fitter's own `loss_val_grad`, `loss_val_grad_hessp` and `loss_val_grad_hess`.
  For every call it records wall time, CPU-seconds and peak RSS, plus the HVPs requested and executed. It pins
  itself (HARD RULE) and is debugged on a 16-bin cache merged from 4 `hq_btqt_s24_261215` shards. All numbers
  so far are **DEBUG** (12 cores on a node at load 500-830). They are not benchmark results.
- **Next action (orchestrator):** once `hq_btqt_s24_261215` is merged, write the synthetic gen card for it and run
  the floor, then each variant from `261216-bench-builds`, with the commands in **README** below. Use the production
  card (L5) instead once it exists.
- **Blocking on:** the cache merge (L4) for benchmark runs; the variant builds (`261216-bench-builds`).
- **Running:** nothing. Every debug process has exited, and the core registry `/tmp/ad-stack-bench-cores/` is empty.

---

## README — how to run a benchmark

**What a variant is.** A variant is only paths:

- `--scetlib <tree>` (the tree's `setup.sh` is sourced: its compiled `scetlib_qT` and its `py/`);
- `--scetlib-build <dir>` if the build is not `<tree>/build`;
- `--scetlib-tf <file>`: a `scetlib_tf.py` that shadows the tree's, for the Python-only MRs !43/!47 on top of a C++
  build;
- `--wremnants <tree>` (default: the HQ-name-bridge worktree `/work/submit/lavezzo/alphaS/WRemnants-hq-names`,
  #808, which the `hq_*` names need);
- `--rabbit <tree>` (default: that WRemnants tree's `rabbit/`).

!50 needs no `--scetlib-tf`: its own `py/scetlib_tf.py` passes `reuse_fo=True`, so a !50 C++ build is used with its
own `py/`. Gauss-Newton (!47 / WRemnants #806) is `--second-order off`. The JSON records which `scetlib_tf.py` and
`scetlib_qT*.so` were actually imported, with their sha256 and the git HEAD of each tree. So each run records which
build it used.

**Timing run of one variant (full cache, synthetic gen card), exactly:**

```bash
H=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261216-percall-harness
D=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261216_percall_harness
C=/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/scetlib_ad_caches/hq_btqt_s24_261215/merged/hq_btqt_s24_261215.npz
IMG=/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/bendavid/cmswmassdocker/wmassdevrolling:v69

# once, after the merge: the synthetic gen-level card on the cache's own (qT, |Y|) grid (70 x 11)
singularity exec --bind /scratch/,/work/,/home/,/ceph/,/cvmfs/ $IMG env \
    BENCH_SCETLIB=/work/submit/lavezzo/alphaS/scetlib-s24-cache \
    BENCH_WREMNANTS=/work/submit/lavezzo/alphaS/WRemnants-hq-names BENCH_THREADS=8 \
    bash $H/scripts/env_incontainer.sh python3 $H/scripts/make_gen_card.py --cache $C --out $D/full770/card_gen.hdf5

# timing: lg / hvp_first / hvp_next (5 points x 3 HVPs) + the post-fit dense Hessian 3x at one point
$H/scripts/run_bench.sh --label E0_floor --cores 0-127 \
    --scetlib /work/submit/lavezzo/alphaS/scetlib-s24-cache \
    --cache $C --card $D/full770/card_gen.hdf5 -- \
    --pm-args "gen_level=1 anchor_source=cache signal_proc=Zmumu" \
    --reps 5 --warmup 1 --hvp-per-point 3 --hess-reps 1 --hess-warmup 1 --hess-repeat 3 --skip seq

# HVP counts (!43): scripted stock-minimiser sequence + 3 post-fit dense Hessians
$H/scripts/run_bench.sh --label E0_floor_counts --cores 0-127 \
    --scetlib /work/submit/lavezzo/alphaS/scetlib-s24-cache \
    --cache $C --card $D/full770/card_gen.hdf5 -- \
    --pm-args "gen_level=1 anchor_source=cache signal_proc=Zmumu" \
    --skip lg,hvp,hess --seq-iters 4 --seq-cg 6 --seq-reject-every 2 --seq-hess 3

# a Python-only variant on the same C++ build, e.g. !43:
#   ... --scetlib /work/submit/lavezzo/alphaS/scetlib-s24-cache --scetlib-tf <bench-builds>/py/scetlib_tf.py ...
# a C++ variant: --scetlib <bench-builds tree> [--scetlib-build <dir>]
# compare (markdown; first JSON = reference for the bitwise agreement check):
python3 $H/scripts/summarize.py $D/runs/E0_floor_*.json $D/runs/<variant>_*.json
```

- Outputs go to `$D/runs/` (or `--out`). Each run writes `<label>_<time>.json` with the conditions, the provenance,
  every call record and the summary statistics, plus `_numbers.npz` with the first measured loss, gradient, HVPs and
  the param-model block of the dense Hessian, for the cross-variant agreement check. The log is symlinked into this
  task's `logs/` and every launch is appended to `logs/launches.txt`. Runs are detached unless `--fg` is given.
- **With the production card (L5)**, use `--card <card.hdf5>` and `--pm-args ""`. That is the reco path, with the
  anchor taken from the theory correction. If the comparison should include the lattice term or the wall, add the
  fit's `-r ...` / `--constraints ...` options through `--rabbit-args "..."` (they change the loss). The minimiser
  options do not matter here: no minimisation is run.
- **Core sets (HARD RULE).** This node has 2 × 192 physical cores, and the HT sibling of CPU *c* is *c* + 384. There
  are two 128-core sets inside one NUMA node each, `0-127` and `192-319`. The third, `128-191,320-383`, spans both
  nodes, so do not compare it against the other two (rule 4). `percall_bench.py` refuses:
  - a core list that holds two hyperthreads of one core;
  - a core list that overlaps the cores, or the HT siblings, of any live harness (registry `/tmp/ad-stack-bench-cores/`).
- **Threads.** `--threads` (default 128) is passed to the param model as `threads=`. `OPENBLAS_NUM_THREADS` stays at
  what a real fit gets from `narf/setup.sh`, i.e. min(64, `--threads`). `OMP_NUM_THREADS` stays at 1, as in a real fit.
- **Statistics.** Warm-up calls are recorded but excluded. The summary gives the median, min, max, MAD and
  (max − min)/median, for wall time and for CPU-seconds.
- **Cost on the full cache:** not measured. The debug cache gives 5-8 s per HVP at 12 threads and 16 bins. Scaling
  that by bins/threads gives a guess of 15-40 s per HVP, and so 15-40 min per dense Hessian (~62 HVPs) at 128
  threads. A floor timing run with the options above (setup + 5 × (LG + 3 HVPs) + 1 warm-up and 3 measured
  Hessians) would then take ~1.5-3 h, and the counts run about the same. With !43, Hessians 2 and 3 cost nothing.
  Check `free -g` before launching: the RSS of a 770-bin load has not been measured (16 bins: 5.0-5.5 GB, mostly
  TensorFlow and the beam grids).

---

## Log

### 2026-12-16
- Read the study logbook (HARD RULE, Ledger L7, Decisions), the ad-fit-speed Findings, and the START HEREs of
  `261215-call-cost-anatomy` and `261215-hvp-cost-next`. Their timing scripts (`ab.py`, `cov_sim.py`,
  `ab_shared_prod.py`) call `ScetlibCachedXsecTF` directly, below rabbit. I reused their method: arms in one process,
  nudged points, VmHWM reset per call. I went one level up, to the rabbit Fitter, so that the TensorFlow plumbing a
  fit pays (`py_function` hops, revrev HVP, the `tape.jacobian` while-loop) is inside the timed call.
- In-fit call path, checked in the code. `fitterAD.sh` runs with `--jitCompile off` and rabbit's default
  `--hvpMethod revrev`, and the post-fit Hessian is `tape.jacobian` (no `--hvpBatch`):
  - each `loss_val_grad` costs one `values_and_jacobian` replay;
  - each revrev `hessp` costs one `_hvp_memo` request → `hvp()`;
  - the dense Hessian costs one request per row with a non-zero SCETlib seed.

  !43 (`9179177b`) widens `_hvp_memo` from 2 entries to every direction of the current p. !47 adds
  `second_order_enabled`, read at run time. !50's `scetlib_tf.py` passes `reuse_fo=True`: its C++ memo is opt-in.
- Small cache: shards job0005, job0006, job0026, job0027 (|Y| 0-0.3 × qT 4-8 GeV, 16 bins, 65 params) merged with
  `scetlib_cache.merge_bin_caches` (the repo merge) → `$D/smallcache16/cache.npz` + `cache.conf` (the run's
  runcard) (evidence: `logs/make_small_cache.log`). Synthetic gen card → `$D/smallcache16/card_gen.hdf5`. The floor
  tree was only imported: nothing built, modified or ctested in it.
- dbg0: the param model refused `resumTransition2` and `hq_blend_c` as inert on this cache. The transition point acts
  at higher qT, and the charm window sits below qT 2.8 GeV. Added `--pm-drop`, which writes a `fit_params=` token
  without them. **Debug only:** on the full cache all parameters should be live.
- dbg1 (lg/hvp) and dbg2 (floor vs a test `scetlib_tf` = floor + the !43 diff, `variants/*_TEST.py`): the harness
  runs end to end. Counts and timings are in Result §2.
- Bugs found and fixed while debugging:
  1. `nproc` printed 1 because GNU `nproc` honours `OMP_NUM_THREADS`. It is now recorded with that variable unset,
     and also as seen with it.
  2. `--second-order off` had no effect in dbg3. An unreferenced `@contextmanager` generator is closed by the garbage
     collector, whose `finally` restores the switch. The harness now keeps the reference and checks that the switch
     is off (dbg4: GN HVP 3 ms, GN dense Hessian 1.8 s).
  3. `narf/setup.sh` overrides the BLAS caps: it sets `OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=64`, so dbg0-4
     ran OpenBLAS with 64 threads on 12 cores. The caps are now applied after every setup (dbg5).
  4. A crashed run left its registry file behind. The registry is now released with `atexit`, and a dead PID's entry
     is ignored.
- Refusal tests: a core list overlapping a live run's HT siblings was refused, and so was `100,484` (two hyperthreads
  of one core) (evidence: `logs/dbg_clash_*.log`, `logs/dbg_smt_*.log`).
- `variants/` holds two TEST files used only to exercise the harness: `scetlib_tf_floor_plus43_TEST.py` (floor
  `scetlib_tf.py` + `git diff 241f3222 mr/43`) and `..._plus43_47_TEST.py` (+ `git diff mr/43 mr/47`). They are not
  the benchmark variants; those come from `261216-bench-builds`.
- dbg5 (final code, floor + !43 test `scetlib_tf`): all blocks were run, with a warm-up dense Hessian (one Hessian)
  and the sequence without post-fit Hessians (evidence: `logs/dbg5_floor43tf_final_261216_082234.log`, JSON in
  `$D/debug/`).

---

## Result

**What kind of evidence this is.** Every number below is a **DEBUG** number. It comes from the 16-bin cache, 12
cores and 12 SCETlib threads, on a node at load 500-830 whose HT siblings of our cores were 85-100 % busy with other
users' jobs. Only three things here should be quoted:
- the HVP counts, which do not depend on load or bins (given the same fitted-parameter set);
- the bitwise agreement;
- the behaviour of the harness.

The "!43" arm is a test file, floor `scetlib_tf.py` + the !43 diff (`variants/scetlib_tf_floor_plus43_TEST.py`), not
a `261216-bench-builds` build.

**What differs from the in-fit call.** The card is synthetic: gen-level (`gen_level=1`, no response fold), flat
yields with Asimov data, bin-by-bin stat on, no experimental nuisances, `anchor_source=cache`. In the debug runs the
scale envelope also applied at every qT (`scale_envelope_qt_min=nan`), because the cache stops at 8 GeV, and two
inert parameters were dropped (55 of 65 SCETlib parameters fitted, plus 2 envelope nuisances = 57). Everything below
the param model's `compute()` is the in-fit code: the SCETlib calls, the `py_function` bridge, rabbit's
`loss_val_grad*` and `tape.jacobian`. What a production reco card adds is the R fold (one matvec) and thousands of
zero-seed rows in `tape.jacobian`. Upstream measured those rows at ~13 ms each (3721 rows in 49 s,
`scetlib_tf.py` `hvp()` note). The harness takes the production card unchanged when it exists.

### 1. Per-call timings (DEBUG, floor + !43 test file, dbg5)

| call | n | wall s median [min, max] | CPU s median | CPU/wall | peak RSS GB | HVP exec/req per call |
|---|---|---|---|---|---|---|
| setup (cache load, model, fitter) | 1 | 60.3 | 189.5 | 3.1 | 5.04 | 0/0 |
| lg (loss+grad, fresh displaced point) | 3 | 1.70 [1.70, 1.92] | 13.4 | 7.9 | 5.38 | 0/0 |
| hvp_first | 3 | 4.80 [4.25, 4.84] | 32.8 | 6.8 | 5.38 | 1/1 |
| hvp_next | 6 | 4.81 [4.26, 5.57] | 32.8 | 6.8 | 5.40 | 1/1 |
| hess_1 (dense, post-fit) | 1 | 416.7 | 1805.8 | 4.3 | 5.44 | 55/56 |
| hess_2, hess_3 (same point) | 1+1 | 0.027, 0.022 | 0.0 | — | 5.44 | 0/56 |

Takeaways:
- One HVP costs ~2.4-2.8 LG in CPU-seconds, consistent with the ~2.6 LG of ad-fit-speed Finding 1.
- The dense Hessian is 55 HVPs, one per fitted parameter with a SCETlib seed. The 2 envelope nuisances have none.
- **CPU-seconds were stable to < 1 % while wall time moved by up to 47 %.** The CPU-seconds were 32.7-33.0 s for each
  of 9 HVPs, and 1811 vs 1806 s for the warm-up and measured Hessians, whose wall times were 284 vs 417 s. Load rose
  from 696 to 827 during the run.

### 2. HVP counts, executed vs requested (the !43 question)

Same options in both arms; dbg2: 2 iterates × 3 CG HVPs, every 2nd trial step rejected, 2 post-fit dense Hessians.

| arm | hessp calls | HVPs requested | HVPs executed | per-call: hess_1 / hess_2 executed |
|---|---|---|---|---|
| floor (2-entry memo) | 7 | 119 | 117 | 55 / 55 |
| floor + !43 test file | 7 | 119 | 61 | 55 / 0 |

dbg5 (!43 file, 3 × 4 CG, no Hessians) gave 14 requested and 12 executed: the 2 directions re-requested after the
rejected step were served.

Takeaways:
- With !43, the 2nd and 3rd post-fit Hessians cost 0 HVPs (0.02 s against 170-300 s in debug), as !43 claims.
- After a rejected step CG restarts, and its first directions repeat exactly. !43 serves them, while the floor's
  2-entry memo serves them only if CG took ≤ 2 directions.
- The 56th request of a dense Hessian is a duplicated direction. Even the floor serves it.

### 3. Agreement

Floor and the !43 test file are **bitwise identical** in every saved output: loss, gradient, HVPs, and the
param-model block of the dense Hessian (`summarize.py`, dbg2 pair). The agreement check works: a run with other
options (dbg4: nudge points, GN) shows O(1) differences.

**Read.** The harness measures what the study needs.
- !43 is a pure count effect: identical numbers, 55 × (n_Hessians − 1) fewer HVPs in a post-fit plus the
  re-requested CG directions.
- !50 and the C++ changes will show up as a lower CPU-seconds per HVP / LG at the same counts.
- GN removes the SCETlib term from both.

Two things the orchestrator has to decide, below in Findings 2-3: the HT siblings are not ours, and the real fit's
`threads=0` default.

---

## Findings

1. The harness reproduces what !43 claims. Executed HVPs fall 117 → 61 over the debug sequence. The 2nd and 3rd
   post-fit dense Hessians cost 0 HVPs, and results are bitwise identical. — (evidence: `$D/debug/dbg2_*_DEBUG.json`)
2. **`SCETlibADParamModel` default `threads=0` resolves to `os.cpu_count()` = 768 on this node, whatever the affinity
   mask** (`xsec_backend.configure`). `fitterAD.sh` passes no `threads=`, so a production fit runs 768 SCETlib worker
   threads, even under `taskset`. L8 fits under the HARD RULE must add `threads=128` to the model spec. — (evidence:
   `xsec_backend.py` `configure()`: `nthreads = int(threads) if threads else (os.cpu_count() or 8)`)
3. **On this node at the current load, the HT siblings of any core set are 85-100 % busy with other users' jobs**
   (sampled every 30 s in every debug run). The harness guarantees disjoint cores and siblings among OUR runs only,
   and records the siblings' busy fraction. It cannot keep them free. — (evidence: `busy_*`/`sampler` in the JSONs)
4. With BLAS capped, CPU-seconds per call was the stable metric (< 1 % spread) while wall time drifted 30-47 % within
   one run. Under OpenBLAS's uncapped 64 threads on 12 cores (dbg1/dbg2), CPU-seconds per HVP were 42-97 s instead of
   32.8 s. That inflation was not attributed: OpenBLAS spinning and SMT contention are both possible. — (evidence:
   dbg1/dbg2 vs dbg5 JSONs)
5. `narf/setup.sh` (sourced by every WRemnants setup) sets `OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=min(nproc --all, 64)`,
   whatever the core count of the job. — (evidence: `narf/setup.sh` l. 7, 17)
6. A `@contextmanager` switch entered without keeping a reference (`ctx(...).__enter__()`) is undone by the garbage
   collector. Use `with`, or keep the object. — (evidence: dbg3 vs dbg4)

---

## Open questions

- The RSS and the per-call cost of the 770-bin load: first full run.
- The reco path, with a production card and the R fold, is untested (no card yet). It is used only in the param
  model constructor, and the harness code does not depend on it.
- How the 3 post-fit Hessians are split by `profile` (cov / impacts / hists) is not traced (ad-fit-speed open item).
  The harness defaults to `profile=True` for all three, and `--hess-profiles TFT` changes it. The SCETlib directions
  do not depend on `profile`, so the !43 count is unaffected.
- The floor re-pays one LG replay on the first `hessp` after a return from a rejected trial (`values_and_jacobian`
  holds one entry). The sequence counts it (`lg_replays`); it is candidate #4 of `261215-hvp-cost-next`, not in any
  MR.
