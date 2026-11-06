# Building a SCETlib AD cache on HTCondor (our account, our cluster)

How to build a cache as one condor job per bin group on the CMS global pool from submit,
and merge it. The driver is SCETlib's `examples/matched_ad/condor_cache_build.py`
(MR !25 into `autodiff-sigmaul`). Our wrapper, which carries our paths and defaults, is
`workflows/scetlibCacheCondor.sh`. For why the build splits by bin and not by member,
and what each stage costs, see `scetlib_ad_cache_build_parallelism.md`. Study record:
`studies/condor-cache-build/`.

## Recipe

```bash
# 0. once per SCETlib checkout: build it with scetlib_DATA_DIR INSIDE the checkout
workflows/scetlibCacheCondor.sh build            # in-container cmake + bootstrap, ~2 min (clad reused)

# 1. from a plain login shell on submit (NOT in the container: condor_submit is not there)
workflows/scetlibCacheCondor.sh submit <name> [-c <runcard>] [driver opts] [-- prepare_cache args]
workflows/scetlibCacheCondor.sh status   <name>
workflows/scetlibCacheCondor.sh resubmit <name>      # only jobs neither done nor queued

# 2. merge (enters the container itself)
workflows/scetlibCacheCondor.sh merge <name> --check 3
#   -> /ceph/.../alphaS/scetlib_caches/<name>/merged/<name>.npz  + <name>.conf (the runcard)
```

Defaults in the wrapper:
- The checkout is `SCETLIB_CONDOR_SRC`, currently `/work/submit/lavezzo/alphaS/scetlib-condor-cache-main/scetlib-cms`, branch `condor-cache-build`.
- Run directories go under `/ceph/submit/data/group/cms/store/user/$USER/alphaS/scetlib_caches/`.
- The runcard is WRemnants' `scripts/rabbit/scetlib_ad/conf/Z_CT18Z_N3p0LL_FranksVals.conf`. It carries the correction grid in `[Grid_*]` as of WMass/WRemnants PR #758; before that the runcard had no grid, and `submit` refuses it.
- `--n-train 9` is always passed, because every production cache used 9.

Everything after `--` goes to `prepare_cache.py`, for example `-- --pdf-eig 29`.

The full correction grid (1 Q × 17 |Y| × 70 qT = 1190 bins) becomes 357 jobs:
- 68 single-bin jobs, for qT below 2 GeV, at 4 CPUs with a 40 h MaxRuntime;
- the rest are runs of at most 4 bins within one |Y| row, at 4 CPUs with an 8 h MaxRuntime.

## Account and cluster settings (what the driver writes)

- **Pool and sites:** CMS global pool via `+DESIRED_Sites`, plus the `HasSingularity` and
  bad-entry requirements copied from `prod/scetlib_run/scetlib-manage-condor-submit.py`.
- **Accounting and proxy:** `+AccountingGroup = "analysis.$USER"`, and the x509 proxy at
  `~/x509up_u$(id -u)`. Check it has time left with `voms-proxy-info -timeleft`.
- **Runtime tarball:** contains `build/lib`, `build/bin`, `py/`, `prod/scetlib_run`,
  `examples/matched_ad`, `setup.sh`, and the beamfunc grids (dereferenced). It is about
  290 MB with only CT18ZNNLO and about 1 GB unpacked. Jobs fetch it with xrdcp from
  `root://submit50.mit.edu//data/...`, so **the run directory must be under
  `/ceph/submit/data`**. Reuse one across runs with `--runtime-tarball`, but only while the
  build is unchanged.
- **Image:** given as `wmassdevrolling:latest`, but resolved to its `.flat/<hash>` target
  at submit time. `latest` moves, and the compiled extension (python 3.13) belongs to one
  image.
- **Retries:** `on_exit_hold` on a non-zero exit, then release up to 4 starts in total,
  then removal. The release and remove limits meet, so no job sits held forever (see the
  5 TeV W run lesson in memory).

## What a cache records about its build

- **`git`** (MR !25, 94613d9): JSON text with `{commit, branch, diff}`, where `diff` is
  `git diff HEAD` of the SCETlib checkout. Every cache written through
  `scetlib_cache.save_cache` gets it, condor shards included. A condor job has no `.git`,
  so `submit` ships the same three strings in the tarball (`GIT_INFO.json`).
  `merge_bin_caches` and `merge_shards` copy it into the merged cache, and refuse shards
  whose `git` differs. `submit` refuses to reuse a tarball made from a different commit
  or diff. Read it with
  `json.loads(str(np.load(cache)['git']))`. Caches built before this have no `git` field.
- **The fingerprint** is a string inside the rules and fixed-order blobs: physics settings
  (boson, orders, PDF, Ecm, scales, tolerances, alphas, EW), with no bins and no code
  version. The merge requires it to be identical in every shard and copies it unchanged.
  The loader refuses a calculation whose fingerprint differs.

## Measured (2026-11-05)

| what | number |
|---|---|
| 1 bin, qT 2-2.5, `--pdf-independent`, rel 1e-3, local 8 threads | 5.3 min, 46.7 MB, 0.73 GB RSS |
| 1 bin, qT 1.5-2, same, condor 2 cpus (Caltech) | 26 min wall (rules 16.6 min), 45.9 MB |
| 1 bin, PDF-dependent `--pdf-eig 1 --as-pair off`, local 8 threads | 5.7-8.0 min, 1.2 MB |
| tarball write (CT18ZNNLO only) | 202 s |
| merge + `--check 2`, 2 bins | ~1 min, 0.7-1.5 GB |
| 2-bin jobs, qT 2-3, condor 2 cpus (Caltech, Wisconsin) | rules 49-51 min, ~76 MB |

Validation: merged caches replay their shards **bit for bit** (values and Jacobian) for
both PDF-dependent (`merge_bin_caches`) and PDF-independent (`merge_pdfind_caches.py`,
Valentina's branch only) shards.

**Not measured yet:** a production-member bin (`--pdf-eig 29`, the αs pair) on condor, and
above all the qT [0, 0.5] row. Single-machine builds put that row at 6-13 h on many
threads. It may not fit 40 h on 4 CPUs, and many glideins end around 48 h. **Pilot the
two lowest qT rows first** (a runcard with only those qT edges) before submitting all
357 jobs.

## Pitfalls

1. **Big CPU requests do not match.** 8-CPU jobs sat idle for 25 min while nothing on the
   schedd was running above 2 CPUs, and 2-CPU jobs matched within a minute. The driver
   defaults to 4. The node set only uses about 3-4 cores per bin anyway.
2. **`scetlib_DATA_DIR` is compile-time.** The job binds its sandbox onto the build path,
   so the data dir must be inside the checkout. `submit` refuses a build configured
   otherwise, and `scetlibCacheCondor.sh build` configures it correctly.
3. **LHAPDF.** A bare `singularity exec` (as opposed to `run`) has no `LHAPDF_DATA_PATH`
   and fails with "Info file not found for PDF set". The job script and the wrapper both
   set the cvmfs path.
4. **`condor_q` fails transiently.** A watcher that reads empty output as an empty queue
   gives false alarms. Check the exit code, as `status` does.
5. **Use the system python3 (3.9) on submit.** The driver's `submit`, `status` and
   `resubmit` use only the standard library, so no import stubs are needed. This is
   unlike `scetlib-manage-condor-submit.py`.
6. **Shards are not bit-reproducible.** A rebuilt bin differs from an earlier build of it
   at about 1e-4. `--check` compares the merged cache with ITS OWN shards. Never compare a
   condor-built cache with a single-machine one and expect zeros.
7. **numpy's CPU dispatch differs across hosts, so PDF-INDEPENDENT shards may not merge.**
   On an AVX-512 (x86-64-v4) host, `np.geomspace` comes out one ulp away from an AVX2 host
   at 4 of 120 and 15 of 400 points (numpy 2.4 in the container). The PDF-independent W_k
   and FO x grids are built that way and stored in every shard, and `merge_pdfind_caches.py`
   requires them to be identical. In the first condor test, one shard from an AVX-512 node
   (`blade-03-02`) would not merge with three from AVX2 nodes ("wk_x_grid differs").

   **Pinning numpy dispatch does NOT fully fix it.** The job wrapper now sets
   `NPY_DISABLE_CPU_FEATURES="X86_V3 X86_V4 AVX512_ICL AVX512_SPR"` (MR !25), and locally
   that gives exactly the AVX2 result. But the pinned rerun on `g27n01.hep.wisc.edu` still
   differed at 1 of 120 points from the three unpinned AVX2 shards, and from every path we
   can emulate locally. The real fix is in the grid code (Valentina's
   `scetlib_fo_pdfind.py:273` and `prepare_cache.py`): build these grids in a way that does
   not depend on the CPU. Until then, a multi-host PDF-independent build is not guaranteed
   to merge. Our submit node is AVX-512, so a hand-built cache there will not merge with
   condor shards either.

   **PDF-DEPENDENT caches (production) are not exposed.** `merge_bin_caches` compares only
   global quantities that come from the C++ and the runcard (anchor, names, rule options,
   fingerprints). Per-bin numerics stay inside the bin. Each job logs its CPU and numpy's
   active dispatch groups (`=== cpu ...`), so a mismatch can be diagnosed.
8. **The fit needs the runcard and the cache together.** `merge` copies the runcard next
   to the merged cache as `<name>.conf`. A PDF-dependent cache carries no setup recipe of
   its own; the same is true of a single-machine build.
