# Building a SCETlib AD cache on HTCondor (our account, our cluster)

How to build a cache as one condor job per bin group on the CMS global pool from submit,
and merge it. The driver is SCETlib's `examples/matched_ad/condor_cache_build.py`
(MR !25, merged into `autodiff-sigmaul` 2026-12-10 as 241f3222). Our wrapper, which carries our paths and defaults, is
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
- The checkout is `SCETLIB_CONDOR_SRC`, default `/work/submit/lavezzo/alphaS/scetlib-cms` (`autodiff-sigmaul`, which has the driver since !25 merged), built in v69 by `scetlibCacheCondor.sh build` (clad in `.work/`, as CI). The image default is v69.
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
  **Since !25 merged (505c69c) the tarball is content-addressed:** it is written as
  `<name>.<sha256>.tar.gz` and never overwritten, so a `--remake-tarball` can no longer swap the
  runtime under a queued run. A reuse picks the newest tarball made from the same commit and diff.
  The manifest records `tarball_sha256`, and `condor_cache_job.sh` checks the digest against the name
  before unpacking (this also catches a truncated xrdcp; the job prints "runtime tarball digest OK").
  Runs submitted before the fix have no digest in the name and are not checked.
- **Image:** given as `wmassdevrolling:latest`, but resolved to its `.flat/<hash>` target
  at submit time. `latest` moves, and the compiled extension (python 3.13) belongs to one
  image.
  **Pass the image explicitly** (`latest` moves): **v69** for any build of current `autodiff-sigmaul`
  (post-!32, clad v2.5, LLVM 23), **v67** (`.flat/b4/b4198c00…`, LLVM 22.1.6) only for the old 683c31a-era
  ports and their caches (`../10_environment/runtime_bootstrap.md` §"SCETlib/clad image").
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

## Measured on a production build (2026-11-06 … 11-08, QED+κ cache `qedport_prod_261107`)

770 bins (Q 60-120 × 11 |Y| to 2.5 × 70 qT), 29 eig pairs + αs pair, QED NNLL + κ, port 683c31a: **231 jobs**.
Study `qed-tape-validation`, tasks `261106-port-build-pilot` (Result §4) and `261107-production-build`.

| what | number |
|---|---|
| qT [0, 0.5] single bin, pilot (2 eig pairs) | local 1 h 54 min, condor 2 h 32 min, 1.3 GB RSS |
| qT [0, 0.5] single bin, production members, condor 4 cpus | **30-90 h** (FO bilinear stage over the 3 muF slots, each a full V+jet pass; 80 % of the time) |
| same bins built locally | 2.5-2.7 h at 64-96 threads, 3-5.6 h at 24 threads |
| 4-bin job, qT 2-4, typical host | 4.4 h; slow hosts 2.5-5× slower |
| shard size | ~113 MB raw / ~20 MB compressed per bin |
| whole build | ~1 day wall on condor + local rescue of 10 bins |
| merge | ~646 GiB peak; `--check` 1.33 TB (`../10_environment/big_memory_jobs.md`) |

Consequences:
- **Build the qT [0, 0.5] row (11 bins) locally with many threads from the start.** Send only the rest to condor.
  On condor those jobs run past the 40 h MaxRuntime and the glidein lifetime, and they have no checkpoint.
  The B′ build (`qed-bprime-central/261109-bprime-cache-build` Finding 3, 2026-11-10) did this at 16 threads:
  3.6–5.7 h per bin, **except the |Y| 2–2.5 bin (job0210, 2244 FO nodes)**: still in muF slot 1 of 3 after 12 h at
  16 threads, 15.1 h at 64. Give that bin ≥ 64 threads from the start (2026-12-17, HQ 65-param build: give the
  whole row 96-128 threads each; at 8-48 threads it cost ~31 h wall instead of ~8-10 h,
  `scetlib_ad_cache_build_parallelism.md` §"Same lesson on the HQ build"; for many local builds at once cap OpenBLAS,
  same note §"OpenBLAS is the next ~770 threads"). A failed 4-bin job rebuilt locally takes
  ~23 min at 16 threads, faster than a resubmit. Merging from shards staged on /scratch: 124 min, 633 GiB peak
  without `--check`; the bitwise replay inside the fast-path verify costs no extra (368 GiB peak).
- Pass **`--runtime 86400`**: the 8 h multi-bin MaxRuntime is too short on slow hosts.
- Pilot a few bins (incl. qT [0, 0.5]) with `merge --check` before submitting everything. That is still the right
  first step.

## Sizing the next cache: build only what the fit reads (2026-11-16)

From `studies/n4ll-nnlo-fit` (N4LL |Y| ≤ 3.5 cache, 1050 bins, 51 GB npz + 294 GB rules, ~500 GB resident in the fit).
Decided by Luca: no rebuild of that cache; build the NEXT one this way.

- **|Y| range = the card's gen range (|Y| ≤ 2.5 today), not 3.5.** The param model evaluates every cache bin on every
  call and then drops those outside the card's gen range (280 of 1050 here, ~27 % of memory and replay time). They do
  not model migration into the fit region either: migrating events are scaled by the in-range rnorm, and R has no
  |Y| overflow column (unlike the ptVGen overflow). Grid_Y for 2.5: `[0, 0.15, 0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5,
  1.8, 2, 2.5]`. Only go wider if the card's gen range is widened too.
- **Compact (narrow) rule records**, SCETlib MR !30 (rules v26, our port of 2caa81b): 6152 instead of 12552 B per
  record for massless calculations, so about half the rules memory; HQ calculations keep the wide record. Build from
  a SCETlib that carries !30 (and read with one). Two incompatible "v26" formats exist (autodiff-Ai vs our port;
  `scetlib_cache_format_versions_and_pins.md`).
- Both savings stack: roughly 0.73 × 0.5 of today's rules memory.
- **Fit from the `/scratch` mirror with the raw-rules fast path** (`<stem>.rules.bin` + `.rules.json`;
  `big_memory_jobs.md`). MR !31 makes the stock loader stream too.
- An existing over-wide cache can be cut to the card's range offline (the "subset"), with no physics change; worth it
  only if many more fits will load it.

## Pitfalls

1. **Big CPU requests do not match.** 8-CPU jobs sat idle for 25 min while nothing on the
   schedd was running above 2 CPUs, and 2-CPU jobs matched within a minute. The driver
   defaults to 4. The node set only uses about 3-4 cores per bin anyway.
   **2026-12-15: even 4-CPU/10 GB jobs did not match** (`condor_q -better-analyze`: only 1-CPU slots offered); 1 of
   220 started in ~25 min, the rest were built locally (`studies/ad-stack-benchmark/LOGBOOK.md` Log 2026-12-15
   evening). Check `-better-analyze` within minutes of submitting, and have the local fallback ready.
2. **`scetlib_DATA_DIR` is compile-time.** The job binds its sandbox onto the build path,
   so the data dir must be inside the checkout. `submit` refuses a build configured
   otherwise, and `scetlibCacheCondor.sh build` configures it correctly.
3. **LHAPDF.** A bare `singularity exec` (as opposed to `run`) has no `LHAPDF_DATA_PATH`
   and fails with "Info file not found for PDF set". The job script and the wrapper both
   set the cvmfs path.
4. **`condor_q` fails transiently.** A watcher that reads empty output as an empty queue
   gives false alarms; worse, before c2b91d5 (merged with !25) `resubmit` read a failed `condor_q`
   (rc 1, empty stdout) as an empty queue and requeued every unfinished job. Since c2b91d5 the
   driver's `condor_states` aborts on a non-zero exit or a missing `condor_q`, with rc and stderr,
   before classifying anything, for `status` and `resubmit` alike. Your own watchers must still
   check the exit code.
5. **Use the system python3 (3.9) on submit.** The driver's `submit`, `status` and
   `resubmit` use only the standard library, so no import stubs are needed. This is
   unlike `scetlib-manage-condor-submit.py`.
6. **Shards ARE data-reproducible on current code (corrected 2026-11-06; this pitfall used to
   say the opposite).** On port 683c31a a condor shard equals a local build of the same bins
   in every number: rules, FO grid, member deltas, quadratic form B and B0. That holds across
   hosts (AVX2 vs AVX-512 dispatch) and thread counts (4 vs 16), and replays are bitwise at the
   anchor and at displaced points. The raw BYTES still differ, in uninitialised struct padding
   (`Bin_rule::Site` bytes 9-15, gaps in `GlobalData`/`HardData`) and in the unordered-map bin
   order of the FO-grid block. So compare parsed fields or a replay, never `cmp`
   (`studies/qed-tape-validation/261106-port-build-pilot`, Findings 1-2, `compare_caches.json`).
   The old "~1e-4, depends on the thread layout" was measured on older code
   (`scetlib_ad_cache_build_parallelism.md`, "NOT bit-reproducible") and is also what the
   driver docstring still says. It was not re-investigated why it changed. Re-check before you
   rely on reproducibility for a different build. *(2026-12-17: also true on post-!32 sigmaul afaf4b08 + !40-!44 with
   the HQ card: `merge --check 3` rebuilt 3 shards bitwise, `studies/ad-stack-benchmark/261215-cache-build/logs/merge.log`.)*
   `--check` compares the merged cache with ITS OWN shards, at the anchor only, so it does
   **not exercise B0** (the PDF quadratic form has no linear term at the anchor). To test B0
   through a merge, compare off-anchor (e.g. pdf_eig0 = +1) or at blob level.
7. **numpy's CPU dispatch differs across hosts. Fixed at the source by `log_grid` (MR !25).**
   The PDF-independent x grids came from `np.geomspace`. On an AVX-512 node vs AVX2 nodes they
   differed by one ulp at 4 of 120 and 15 of 400 points, and one further node
   (`g27n01.hep.wisc.edu`) differed again even with numpy dispatch pinned
   (`NPY_DISABLE_CPU_FEATURES`). `merge_pdfind_caches.py` requires the grids to be identical,
   so it refused to merge ("wk_x_grid differs").

   Fix: `scetlib_cache.log_grid(xmin, n)` computes each point in decimal arithmetic at 40
   digits and rounds once, so the bits are the same on every machine. Every point is within
   0.5 ulp of an 80-digit reference; `np.geomspace` was off by up to 8.5 ulp. Both grid sites
   use it: `prepare_cache.py` for the resummed W_k grid, and `scetlib_fo_pdfind.py` for the
   fixed-order projection and singular W_k grids. The numpy pin was dropped.

   **A caution that still applies:** shards built before this fix (`np.geomspace` grids) do
   not merge with shards built after it. Rebuild every shard from one checkout. The `git`
   check refuses the mix anyway.

   The C++ side already reproduces across hosts: merging shards from three sites deduplicated
   5814 W_k rows, all bit-identical. PDF-dependent merges compare only quantities that come
   from the C++ and the runcard. Each job logs its CPU and numpy's dispatch groups (`=== cpu`).
8. **The fit needs the runcard and the cache together.** `merge` copies the runcard next
   to the merged cache as `<name>.conf` (replacing a stale one that differs). Since !25 merged
   (5ba7fc1, 6b8783c), for a PDF-dependent cache it also delivers the run's `variations.conf` beside
   it, because every card in a directory reads that directory's `variations.conf`. It refuses a
   different `variations.conf` already there (or one there when the run had none), and refuses to
   add one to a directory that already holds another cache's card. So **merge each cache into its
   own directory**. `--check` replays the merged cache with the delivered card, not the run dir's. A PDF-dependent cache carries no setup recipe of
   its own; the same is true of a single-machine build.
9. **Jobs can vanish silently: neither done, nor held, nor queued.** Seen twice. In the
   production build, job0137 finished its computation (per its .err) but the shard never
   arrived; it was lost at output/transfer. In the B′ build (`qed-bprime-central/261109-bprime-cache-build`)
   job0184's condor log stopped at the start of the cross-term stage, and the job left the queue
   without being held. A watcher that only fires on failures, holds or the final count misses both.
   **A watcher must check "neither done nor queued"**, which `scetlibCacheCondor.sh status` reports,
   and then `resubmit` or build locally.
10. **After a local rescue, never `resubmit`.** `status` lists bins that were built locally
    (outside the run's shard dir) as missing, so `resubmit` would put them back on condor.
11. **The 8000 MB default memory request can be too small for the cross-term stage.**
    `condor_cache_build.py` defaults to `--memory-mb 8000` / `--long-memory-mb 8000`. A 4-bin job
    of the B′ build (job0077_b254-258) exited 137 after 199 min of the cross-term stage at
    8000 MB. The local copy built in 23 min at 16 threads. One occurrence so far; raise the
    request if more appear.
12. **Black-hole nodes.** One node whose cvmfs was broken (`mh-7662-9.t2.ucsd.edu`, singularity
    "could not open image … input/output error", exit 255 within 1 s) ate a job every few seconds.
    The fix was to add `&& (TARGET.Machine =!= "<host>")` both to the queued jobs (`condor_qedit
    <cluster> Requirements …`) and to `manifest.json` `requirements`, so that `resubmit` carries it
    (`261107-production-build`, Log 2026-11-07 10:30).
13. **The wrapper's default runcard is not a production card.** Its PR #758 version has
    precision 1e-4 and |Y| up to 5. For a production-equivalent cache pass `-c <card>`, e.g.
    `studies/qed-tape-validation/261106-port-build-pilot/conf/qed_kappa_production.conf`
    (production QCD card + `[QED]`).
