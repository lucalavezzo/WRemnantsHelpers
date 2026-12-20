---
title: Loss trajectories of the benchmark fits
slug: <YYMMDD>-<task-slug>
study: <parent study slug>
status: done
created: 2026-12-19
updated: 2026-12-19
owner: study-worker
---

# <task name>

**Task:** Plot loss minus the exact minimum vs wall time and iteration for every benchmark fit, with GN->exact switch markers.

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---

## START HERE (status as of 2026-12-19)

- **Answer:** Plots in ## Result and the Update section.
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

Loss minus the exact minimum (367.13772, E0 = E1) against minimisation wall time and against iteration, parsed from
the fit logs (`/ceph/.../261218_timed_fits/<V>/fit_<V>_*.log`, lines `Iteration N: loss ... elapsed=`). Script:
`scripts/plot_loss.py`. Caveat: wall time on the shared node (load 110-270), not CPU-s.

![loss vs wall time](loss_vs_walltime.png)
![loss vs iteration](loss_vs_iteration.png)

- GN gets close fast in WALL time (G3 is ~0.1 above the minimum within ~20 min; E1 needs ~1 h), but needs ~3x more
  iterations to get there (~150 vs ~40), and then crawls: 0.06 above the minimum after 600 it, barrier stuck at 0.004.
- The exact fits ALSO plateau, at ~0.02 above the minimum (E1 from ~1.2 h to 3.3 h; E0 from ~3.5 h to 11 h), then
  drop to convergence once the barrier sub-problems converge and mu shrinks. The plateau is the barrier phase for both
  modes; GN never leaves it.

### Update 2026-12-19 (evening): all runs, switch markers
`scripts/plot_all.py`: every benchmark fit; two-leg runs (GN → warm exact) drawn as one curve with legs summed, a dot at
the switch. "main" = the stack/recipe runs; "minimisers" = the minimiser variants. Wall time on the shared node
(conditions differ between runs; see each task), so read the iteration plots for like-for-like.

![main vs wall](all_main_vs_walltime.png)
![main vs iteration](all_main_vs_iteration.png)
![minimisers vs wall](all_minimisers_vs_walltime.png)
![minimisers vs iteration](all_minimisers_vs_iteration.png)
