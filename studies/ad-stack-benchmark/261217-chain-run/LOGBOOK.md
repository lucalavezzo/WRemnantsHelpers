---
title: L5 chain run on the merged hq_btqt_s24 cache
slug: 261217-chain-run
study: ad-stack-benchmark
status: paused        # active | done | paused | abandoned
created: 2026-12-17
updated: 2026-12-17
owner: study-worker
---

# L5 chain run on the merged hq_btqt_s24 cache

**Task:** Does the L5 chain (massive correction from the merged `hq_btqt_s24_261215` cache → full-stat histmaker → setupRabbit card → `SCETlibADParamModel` load + one prefit evaluation) run for real and give the benchmark card, and at what wall/CPU/RSS per step? No fit.

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---

## START HERE (status as of 2026-12-17 05:15)

- **Answer:** step 1 (massive correction) DONE: 13.6 min / 96.8k CPU-s / 189 GiB at 128 threads. Step 2 (full-stat
  histmaker) RUNNING but NFS-bound: 20 923 / 46 936 files after 3 h 50 min of loop, now ~700 files per 30 min, so
  possibly 10-18 h more at the current NFS throughput. Steps 3 (card) and 3b (model load test) are scripted, not run.
- **Next action:** when `logs/histmaker_hqs24.log` shows "Output saved in" and `/usr/bin/time` "Exit status: 0":
  `bash scripts/run_card.sh > logs/card_hqs24.log 2>&1`, then
  `setsid nohup bash scripts/run_model_test.sh > logs/model_test_gate.log 2>&1 &` (log symlink `logs/model_test.log` →
  `/ceph/.../261217_chain_run/model_test/model_test.log`). Pass: "fitting 57 of 65 ... + 2 envelope", N(0,1) priors on
  the 12 `hq_*`, `NPDomainConstraints` tanh_2_softplus, LatticeCSTerm armed, finite prefit, `fitresults_modeltest.hdf5`.
- **Blocking on:** histmaker throughput (the `/scratch` NFS mount, shared with other users' readers).
- **Running:** histmaker PID 1032854 (`mz_dilepton.py`, -j 300, ~160-175 GB RSS), log `logs/histmaker_hqs24.log`,
  output `/ceph/submit/data/group/cms/store/user/lavezzo/alphaS/261217_histmaker_dilepton_unfolding/mz_dilepton_hqs24adcorr.hdf5`.

---

## Log

### 2026-12-17
- 05:15 handed back to the orchestrator with the histmaker still running (no point idling ~10-18 h). NFS evidence:
  `nfsiostat` on `/scratch/submit`: avg read queue 443 ms/op (RTT 0.7 ms), i.e. client-side queueing; the process reads
  32-119 MB/s and uses ~18 cores.
- 04:45 histmaker at 20214/46936 files (1.64e9 events) after 3 h 20 min of loop; slowing: 30-min increments fell from
  ~6300 to ~750 files. Still NFS-bound: 294 D-state threads, 1680 % CPU, the process reads only **32 MB/s** from
  `/scratch` (node 51 % idle, 34 % iowait). Left running; no ETA.
- 01:40 histmaker event loop is **I/O-bound on the NFS `/scratch` NanoAOD mount**: node 49 % idle, 37.6 % iowait; ~290 of
  its threads in D state, ~10 cores busy instead of -j 300; 1.1e5 evt/s, 1767/46936 files after 20 min of loop
  (n4ll-nnlo-fit's run of the same command had a 2 h loop). Other heavy NFS readers on the node (another user's
  ~265 D-state python threads). Nothing to change on our side; wall time of this step is not representative.
- 00:56 histmaker launched (`scripts/run_histmaker.sh` = chain-prep `histmaker.sh` = `workflows/histmaker_unfolding.sh -e ...`,
  full stat, -j 300), PID 1032854, output `/ceph/.../alphaS/261217_histmaker_dilepton_unfolding/` (log `logs/histmaker_hqs24.log`).
- 00:54 correction DONE, exit 0 (log `logs/make_corr.log`): `/ceph/.../alphaS/261217_theorycorr_hqs24/scetlib_dyturbo_LatticeNPLambda4Bugfix_FranksValsVars_CT18Z_N3p0LL_N2LO_adcorrHQS24_CorrZ.pkl.lz4`,
  linked into the worktree's wremnants-data overlay. 128 threads: wall 13:35, user+sys 96 789 CPU-s (11 874 % CPU), max RSS 198.5e6 kB = 189 GiB.
  Structural check (`logs/check_corr.log`, chain-prep `check_corr.py`): 11 |Y| × 70 qT × 40 vars, all finite, central
  factor (cache/MiNNLO) 0.718-1.072, first |Y| row 0.735 → 1.063; recorded config qed_isr off, bT_qT, blend+mum on,
  tanh_2_softplus s=0.02, FranksVals anchor (λ2_ν 0.15, λ2 = λ4 = 0.4).
- 00:41 correction launched through `mem_gate.sh` (260 GB; MemAvailable 1221 GB, load ~400) — `scripts/run_corr.sh`.
  Cache dir for the converter/fitterAD: own `fitlink` at `/ceph/.../alphaS/261217_chain_run/fitlink/cache.{npz,conf}` →
  the merged `hq_btqt_s24_261215` npz/conf (did not create `$R/fitlink` in the shared cache dir).
- Software: worktree `WRemnants-hq-names` at a60ae3ab (= #808 head; rabbit fdb007ca), SCETlib `scetlib-s24-cache/build`
  25579f9e, image v69 (4d33086f); all via chain-prep `scripts/env.sh` (XRootD-first workaround on).

---

## Result

**What kind of evidence this is.** Production run of the L5 chain (no fit) on the merged 770-bin cache
`hq_btqt_s24_261215`, with the commands tested in [261216-chain-prep](../261216-chain-prep/LOGBOOK.md) Result §4, on
worktree `WRemnants-hq-names` a60ae3ab (#808 head), SCETlib `scetlib-s24-cache` 25579f9e, image v69. Costs are on a
shared node (load 400-700 of 768 threads) and are not pinned per the timing HARD RULE: they are chain costs, not
benchmark numbers. Incomplete: the histmaker is still running, so card and model test are not done.

| step | output | wall | CPU-s | peak RSS | status |
|---|---|---:|---:|---:|---|
| 1. correction (`cache_to_theorycorr.py`, 128 thr) | `/ceph/.../alphaS/261217_theorycorr_hqs24/scetlib_dyturbo_LatticeNPLambda4Bugfix_FranksValsVars_CT18Z_N3p0LL_N2LO_adcorrHQS24_CorrZ.pkl.lz4` | 13 min 35 s | 96 789 | 189 GiB | done, exit 0 |
| 2. histmaker (-j 300, full stat) | `/ceph/.../alphaS/261217_histmaker_dilepton_unfolding/mz_dilepton_hqs24adcorr.hdf5` | > 4 h 20 min (running) | — | ~175 GB so far | NFS-bound |
| 3. card | `/ceph/.../alphaS/261217_Z_2D_card_hqs24/ZMassDilepton_ptll_yll_adexclpdf/ZMassDilepton.hdf5` | — | — | — | scripted |
| 3b. model load test | `/ceph/.../alphaS/261217_chain_run/model_test/` | — | — | — | scripted |

Takeaway for step 1: half the CPU-s of the chain-prep estimate (184k CPU-s on the 759-bin testcache at 16 threads under
load ~1000) at the same ~190 GB peak; on 128 threads the correction is a quarter of an hour, not a bottleneck.

Correction content (`logs/check_corr.log`): 11 |Y| × 70 qT × 40 variations, all finite; central factor
σ_cache/σ_MiNNLO between 0.718 and 1.072, in the first |Y| bin rising from 0.735 at qT < 0.5 GeV to 1.06 at 30 GeV and
falling to 0.93 at 100 GeV, the same as the partial caches in chain-prep (qT ≥ 0.5) with the qT [0, 0.5] row now
present. Recorded config: qed_isr off, `bT_qT`, blend and mum nuisances on, `tanh_2_softplus` s = 0.02, FranksVals
anchor. That is the Stage 24 configuration the study decided on.

Physics read: nothing here bears on α_s. The correction is the massive SCETlib central over MiNNLO, the reshaping of
the low-qT spectrum expected from b/c masses on top of the usual SCETlib/MiNNLO ratio; it is a well-formed input for
the histmaker. Histmaker wall time on this node is set by the NFS mount, not by our job.

---

## Findings

1. The correction on the full 770-bin HQ cache takes 13.6 min / 96.8k CPU-s / 189 GiB at 128 threads — (evidence: `logs/make_corr.log`).
2. The full-stat unfolding histmaker is I/O-bound on the `/scratch` NFS NanoAOD mount when other users read it heavily
   (avg read queue 443 ms/op, 300 threads in D state); the 2 h of the n4ll-nnlo-fit run is not a safe estimate — (evidence: Log 01:40, 04:45, 05:15).

---

## Open questions

- A local or /ceph NanoAOD copy (or condor) for the histmaker would remove the NFS dependence; `workflows/histmaker_unfolding.sh` hardcodes `--dataPath /scratch/...` (not changed here).
