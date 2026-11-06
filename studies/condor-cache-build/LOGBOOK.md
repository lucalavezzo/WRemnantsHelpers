---
title: SCETlib AD cache build over HTCondor
slug: condor-cache-build
status: active
created: 2026-11-05
updated: 2026-11-05
---

# SCETlib AD cache build over HTCondor — logbook

**Goal:** build a SCETlib autodiff cache as one HTCondor job per bin (or per small
cost-balanced bin group) on the CMS global pool, collect the shards and merge them into
one cache. Second deliverable: retire the WRemnants wrapper
`scripts/rabbit/scetlib_ad/build_scetlib_ad_cache.py` -- WRemnants keeps only complete
SCETlib runcards (grid included) and points at SCETlib for the build.
Done when a condor-built, merged cache loads and replays its bins as the shards did, and
the WRemnants PR is up.

---

## START HERE (status as of 2026-11-05)

- **State:** MR !25 READY for review (49d45a2), both condor runs bitwise; Luca merges.
  WRemnants runcard/cleanup in PR #758 (other session).
- **Next action:** after the merge: point `SCETLIB_CONDOR_SRC` at the merged branch build; pilot the
  two lowest qT rows with production members before the full 357-job build.
- **Blocking on:** Luca's merge of !25.
- **Running:** nothing.
- **Summary:** not written yet

---

## Log

### 2026-11-06 (end)
- Luca asked for review-ready: tidy commit 49d45a2 (dropped the missing-merger guard + docstring hedge
  left from the autodiff-sigmaul target; numpy log line without platform.processor()); pushed;
  MR !25 marked READY, description updated with the condor results; up to date with
  autodiff-sigmaul-PDF-rebase (ee05461), no conflicts, 7 files. Luca merges.
- BOTH condor validations PASS. PDF-independent + log_grid, no pin (3870088): 4 shards from 4 sites
  merged, --check 4 bitwise, 34374 -> 22644 W_k rows (11730 shared rows bit-identical). PDF-dependent
  (3870079): 4 shards (Purdue + 3 Wisconsin) merged, --check 4 bitwise; job0001 hit a slow node
  (rules 101.6 min vs 25-37 elsewhere). MR !25 (b4501cf -> autodiff-sigmaul-PDF-rebase) still marked
  Draft on GitLab: undrafting it from here was not permitted; Luca undrafts/merges.

### 2026-11-06 (later)
- MR !25 RETARGETED (Luca) to `autodiff-sigmaul-PDF-rebase` (Valentina's !24), scope = condor scripts
  + log_grid fix + git provenance; numpy pin dropped. Done without rewriting history: merged her
  branch into ours (d992181), then eee6429 (merge_pdfind_caches carries `git`), 66d64c7 (log_grid),
  b4501cf (revert pin, CPU log kept); fast-forward push. MR diff vs her branch: 7 files, +719/-2.
  Worktree `/work/submit/lavezzo/alphaS/scetlib-condor-cache-main/scetlib-cms` REBUILT on the merged
  code (logs/build2.log, rc=0). Validated at b4501cf locally: 2 PDF-independent bins -> merge --check
  bitwise; shards + merged carry git b4501cf; grids == log_grid. Still draft until the condor runs
  3870088 (PDF-independent, log_grid, no pin) and 3870079 (PDF-dependent) merge cleanly.
  The standalone `pdfind-deterministic-grid` branch (ed828c6) is no longer needed.

### 2026-11-06
- Root fix for the PDF-independent grid mismatch (Luca: fix it now, her branch merges soon):
  `scetlib_cache.log_grid(xmin, n)` = decimal arithmetic at 40 digits, rounded once -> correctly
  rounded log grid, same bits on every machine. Used at both grid sites (prepare_cache.py:524
  resummed W_k; scetlib_fo_pdfind.py:273 FO projection + singular W_k). Checks: identical under
  native/AVX2/baseline numpy paths; endpoints exact; max 0.5 ulp vs an 80-digit reference
  (np.geomspace: up to 8.5 ulp, so new grids differ from old by a few ulp, ~1e-15 rel).
  Side finding: merging the 3 same-grid shards from 3 different sites deduplicated 5814 shared
  W_k rows, all bit-identical -> the C++ W_k side is already host-reproducible; only the numpy
  grids were the problem.
  Clean branch for an MR into Valentina's `autodiff-sigmaul-PDF-rebase` (!24): `pdfind-deterministic-grid`,
  ed828c6, worktree `/work/submit/lavezzo/alphaS/scetlib-pdfind-grid` (local, not pushed).
  End-to-end test WITHOUT the numpy pin: cluster 3870088, rundir `/ceph/.../condor_cache_test/pdfind_6bin_loggrid`
  (test branch a4dc521); merge --check auto-runs (`/work/.../scetlib-condor-cache/test/merge_loggrid.log`).
  If it passes: revert the pin in MR !25 (3ceca8e), keep the cpu log line.
- PDF-independent condor test, after the dispatch pin: the pinned rerun of job0001 (g27n01.hep.wisc.edu)
  matches the baseline wk_x_grid (400) but differs at 1/120 points of fo_projection_grid from the
  3 unpinned AVX2 shards, which match the locally emulated baseline exactly. A host path we cannot
  emulate. Conclusion: the pin is not sufficient for PDF-independent multi-host merges; the fix
  belongs in the grid code (Valentina; left alone per Luca). PDF-dependent merges compare only
  C++/runcard-derived globals -> expected safe; testing that on condor now: cluster 3870079,
  rundir `/ceph/.../condor_cache_test/pdfdep_6bin` (test6.conf, --pdf-eig 1 --as-pair off, 2 cpus,
  commit c7068ae; jobs log `=== cpu` dispatch lines).

### 2026-11-05 (later)
- Git provenance (Luca): every cache now stores `git` = {commit, branch, diff} as text
  (`scetlib_cache.cache_arrays`); condor shards get it from `GIT_INFO.json` in the tarball;
  both merges carry it and refuse mixed code; `submit` refuses a stale tarball. Validated
  locally: shard + merged record 94613d9, merge --check bitwise, doctored shard refused.
  MR !25 commit 94613d9 (pushed).
- Condor test: all 4 shards back (rules 16.6 / 51.0 / 20.0 / 49.3 min on 2 cpus; 1-bin
  shards 45.9 MB, 2-bin ~76 MB), but `merge_pdfind_caches.py` refused: "wk_x_grid differs".
  Cause: numpy CPU dispatch. job0001 ran on an AVX-512 host (blade-03-02, like our submit
  node), the others on AVX2 hosts; `np.geomspace(1e-4,1,400)` differs by 1 ulp at 15/400
  points (fo_projection_grid 4, fo_wk_grid 15). Reproduced locally:
  `NPY_DISABLE_CPU_FEATURES="X86_V3 X86_V4 ..."` turns our grid into the AVX2 sites' grid.
  Fix: the job wrapper pins baseline dispatch (MR !25, new commit 3ceca8e; a force-push to
  amend was refused, so it is a 2nd commit). Old v4 shard kept as
  `shards/job0001_b1-3.npz.v4grid`; job0001 resubmitted (cluster 3866260), merge queued.
- Defaults lowered to 4 cpus / 8 GB (8-cpu jobs never matched); amended -> 5f6058d. Pushed as
  `condor-cache-build`, **draft MR !25** -> autodiff-sigmaul:
  https://gitlab.cern.ch/scetlib/contrib/scetlib-cms/-/merge_requests/25 . Undraft after the
  condor 6-bin merge --check passes.
- REBASED onto `origin/autodiff-sigmaul` (4dcbd05) so the MR is standalone, not stacked on
  Valentina's unmerged `-PDF-rebase` (23 commits): branch `condor-cache-build-main`, commit
  12262d5, worktree `/work/submit/lavezzo/alphaS/scetlib-condor-cache-main/scetlib-cms`
  (built, DATA_DIR in-tree). `--pdf-independent` / `merge_pdfind_caches.py` do not exist there;
  `merge` refuses PDF-independent shards with a clear message when the merger is absent.
  Re-validated: 2-bin PDF-dependent local build + merge --check 2 -> bitwise equal
  (`/work/.../scetlib-condor-cache-main/test/merge_test_dep.log`). The old branch
  `condor-cache-build` (0f555ce) is superseded.
- WRemnants side: the other session folds a9e903f5 into WMass/WRemnants PR #758 (no separate PR).
- WRemnants cleanup (a9e903f5, `scetlib-ad-runcards`) HANDED OFF to the session "Ct18Z fits
  with/without lattice constraints" (session_011Fr8FzWq9w8EEJZNAbpC3a), which owns the
  WRemnants PR cleanup: push + PR are theirs. Depends on the SCETlib MR for condor_cache_build.py.
- Condor test cluster 3866245 (2 cpus): job0000 back, 26 min wall at Caltech, 45.9 MB, exit 0.
- Build of `condor-cache-build` @ ee05461: bootstrap rc=0 (`logs/build.log`), DATA_DIR =
  worktree `share/scetlib`, image = wmassdevrolling:latest (python 3.13 extension).
- Driver written (uncommitted, SCETlib worktree): `examples/matched_ad/condor_cache_build.py`
  (`submit`/`status`/`resubmit`/`merge [--check N]`) + `condor_cache_job.sh`. `submit` is
  stdlib-only (runs on the py3.9 host, no stubs); `merge` runs in the container. Image
  symlink resolved at submit (`:latest` moves). Retry: on_exit_hold + release/remove at 4 starts.
- Local timing, 1 bin (qT 2-2.5, |Y| 0-0.5), `--pdf-independent --n-train 9`, rel 1e-3,
  8 threads: **5.3 min, 46.7 MB shard, 0.73 GB peak RSS** (`/work/.../scetlib-condor-cache/test/local_one.log`).
  Note: bare `singularity exec` has no LHAPDF_DATA_PATH; the job script sets it (cvmfs).
- Runtime tarball (build/lib+bin, py, prod/scetlib_run, examples/matched_ad, setup.sh,
  CT18ZNNLO beamfunc dereferenced): 287 MB, 202 s to write.
- Condor test: 6-bin runcard `test/test6.conf` (qT 1.5-3, |Y| 0-1, rel 1e-3) -> 4 jobs,
  cluster 3866244, rundir `/ceph/.../alphaS/condor_cache_test/pdfind_6bin`.
- WRemnants cleanup committed locally (NOT pushed): worktree
  `/home/submit/lavezzo/alphaS/WRemnants-scetlib-ad-runcards`, branch `scetlib-ad-runcards`
  off upstream/main, a9e903f5 -- deletes `build_scetlib_ad_cache.py`, FranksVals runcard gets
  `[Grid_*]` (1190 bins = 357 condor jobs, 68 single low-qT), README build section rewritten.

### 2026-11-05
- Opened. Code lives in SCETlib, branch `condor-cache-build` off
  `origin/autodiff-sigmaul-PDF-rebase` (ee05461), worktree
  `/work/submit/lavezzo/alphaS/scetlib-condor-cache/scetlib-cms`; clad reused (pin
  d93318b5 unchanged). Build recipe `/work/.../scetlib-condor-cache/build_lib.sh`:
  `scetlib_DATA_DIR` = the worktree's own `share/scetlib` (beamfunc sets symlinked in),
  because the OSG wrapper binds the sandbox onto the build path -- a DATA_DIR in the
  reference tree would not exist on a remote worker.
- Starting point: Valentina's `examples/matched_ad/merge_pdfind_caches.py` (2026-11-04,
  PDF-independent caches only) and `scetlib_cache.merge_bin_caches` (PDF-dependent;
  f24da4c lets it take member-less shards). Per-job slicing = `prepare_cache.py --bins LO:HI`.
- What the WRemnants wrapper adds over `prepare_cache.py`: only the grid -> runcard
  `[Grid_*]` writing (defaults = shipped corrections' 70 qT x 17 |Y| x Z window). It lacks
  `--pdf-independent`, and its `--n-train` default (9) differs from upstream's
  `max(9, 1.5 n_params)` -- a condor build must pass `--n-train` explicitly to match production.

---

## Decisions

- 2026-11-05 — driver lives in SCETlib next to `prepare_cache.py` and the merger, on a
  branch off `-PDF-rebase`; not pushed to Valentina's branch without asking — Luca.
- 2026-11-05 — both cache types, merger auto-detected from the shards — Luca.
- 2026-11-05 — cost-balanced job groups (1 bin/job at low qT, groups higher up) — Luca.
- 2026-11-05 — CMS global pool / OSG with xrdcp'd runtime tarball, reusing
  `prod/scetlib_run`'s submit pattern — Luca.
- 2026-11-05 — WRemnants keeps complete runcards (with `[Grid_*]`, NOT a datacard-derived
  grid: that leaves |Y|>2.5 uncorrected) and deletes `build_scetlib_ad_cache.py` — Luca.
