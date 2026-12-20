---
title: Summary figures: phase breakdown and memory
slug: <YYMMDD>-<task-slug>
study: <parent study slug>
status: done
created: 2026-12-19
updated: 2026-12-19
owner: study-worker
---

# <task name>

**Task:** Make the phase-breakdown (CPU-s), post-fit and memory figures from the timed-fits and per-call tables.

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---

## START HERE (status as of 2026-12-19)

- **Answer:** Figures and table in ## Result; superseded for the recipe bar by the summary's phases_cpu_recipe (R150).
- **Next action:** none, task closed.
- **Blocking on:** nothing.
- **Running:** nothing.

<!-- A resume block, not the write-up: the answer with its numbers and caveats goes in
     ## Result. A task that grows into a sub-study (several sessions, several results) also
     gets a SUMMARY.tex, written by the study-summarizer when the orchestrator asks. -->

---

## Log

<!-- Newest first. What was tried, what happened, why — with an evidence path. -->

### 2026-12-19
- <what was tried / observed — (evidence: <path>)>

---

## Result

<!-- Written for a reader who did not follow the task (study-worker.md, "Writing ## Result
     so it reads cold"): the one-line answer is in START HERE, not repeated here; define each quantity,
     ratio and study-specific name (fit IDs, ad-hoc symbols) where you first use it — analysis-wide
     jargon needs no explanation; state comparability caveats BEFORE
     the numbers (on the fly vs cache vs fit, Asimov vs data, linear replica vs rabbit, blinding
     family, PDF/order swap, card or freeze-list difference, excluded points); give each table or
     figure a one-line takeaway; keep process (bisects, commits, retries) in ## Log; end with the
     physics read, checked against AN-25-085 / knowledge/, not against the code. -->

---

## Findings

<!-- One line each. A finding that generalizes beyond the parent study → tell the
     orchestrator; it belongs in ../../../knowledge/. -->

1. <finding> — (evidence: <path>)

---

## Open questions

- <what this task turned up but did not chase>

## Result (orchestrator, 2026-12-19)

Sources: `261218-timed-fits/timing_table.md` (E0, E1, G-fit phases, CPU-s from perf), `261217-percall-timings/table_seq.md`
(per-call RSS), `261219-gn-precond` (A'' minimisation 0.131M + 0.227M CPU-s). Script `scripts/plot_phases_memory.py`.
Caveats: shared node; the recipe's minimisation is NOT yet HARD-RULE timed (261219-recipe-retime), and its post-fit is
E1's (same build, same post-fit), i.e. a projection.

| phase (CPU-s) | E0: F, exact | E1: MPH + !43, exact | recipe: GN(200) → precond exact |
|---|---:|---:|---:|
| setup | 14.7k | 3.1k | 3.1k (E1's) |
| minimisation | 6.36M (13.9 h) | 1.76M (3.85 h) | 0.36M (A'') |
| covariance (dense Hessian) | 226k (29.6 min) | 47.1k (6.2 min) | 47.1k (E1's) |
| impacts (trad + global) | 215k (28.3 min) | 0.4k (6 s) | 0.4k (E1's) |
| hists + EDM | 245k (32.1 min) | 1.2k (16 s) | 1.2k (E1's) |
| **total** | **7.06M (15.4 h)** | **1.81M (4.0 h)** | **~0.41M** |
| peak RSS | 197 GB | 67 GB | ~67 GB |

![CPU by phase](phases_cpu.png)
![post-fit](postfit_cpu.png)
![memory](memory.png)
